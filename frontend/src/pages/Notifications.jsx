import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'

export default function Notifications() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function load() {
    setLoading(true)
    try {
      setItems(await api.notifications())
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

  async function open(item) {
    try {
      if (!item.read) await api.markRead(item.id)
    } catch {
      // A read marker is not important; still open the area.
    }
    navigate(`/area/${item.area}`)
  }

  async function clearAll() {
    try {
      await api.markAllRead()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div>
      <div className="pagehead">
        <div>
          <h2>Notifications</h2>
          <p className="muted">Past notifications stay here.</p>
        </div>
        <button className="button" onClick={clearAll}>
          Mark all as read
        </button>
      </div>

      {error && <div className="error">{error}</div>}
      {loading && <p className="muted">Loading…</p>}
      {!loading && items.length === 0 && <p className="empty">No notifications yet.</p>}

      <ul className="notifications">
        {items.map((item) => (
          <li key={item.id} className={item.read ? 'read' : 'unread'}>
            <button className="link" onClick={() => open(item)}>
              {item.message}
            </button>
            <span className="muted small">{new Date(item.created_at).toLocaleString()}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
