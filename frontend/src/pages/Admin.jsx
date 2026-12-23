import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Admin() {
  const [rows, setRows] = useState([])
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    try {
      setRows(await api.faculty())
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function act(id, action) {
    setError('')
    try {
      const res = action === 'approve' ? await api.approveFaculty(id) : await api.blockFaculty(id)
      setNotice(res.message)
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div>
      <h2>Faculty approval</h2>
      <p className="muted">
        A new faculty account can view posts but cannot post until you approve it. The approval
        records your name and the time.
      </p>

      {error && <div className="error">{error}</div>}
      {notice && <div className="notice">{notice}</div>}
      {loading && <p className="muted">Loading…</p>}
      {!loading && rows.length === 0 && <p className="empty">No faculty accounts yet.</p>}

      <table className="table">
        <thead>
          <tr>
            <th>Email</th>
            <th>Name</th>
            <th>Status</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td>{row.email}</td>
              <td>{row.display_name || '—'}</td>
              <td>
                <span className={`badge badge-${row.status}`}>{row.status}</span>
              </td>
              <td className="row">
                {row.status !== 'active' && (
                  <button className="primary small-btn" onClick={() => act(row.id, 'approve')}>
                    Approve
                  </button>
                )}
                {row.status !== 'blocked' && (
                  <button className="link danger" onClick={() => act(row.id, 'block')}>
                    Block
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
