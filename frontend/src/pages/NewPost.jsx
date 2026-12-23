import { useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api'

const AREAS = [
  { key: 'attendance', label: 'Attendance' },
  { key: 'exam', label: 'Exam Information' },
  { key: 'opportunities', label: 'Opportunities' },
  { key: 'announcements', label: 'Announcements' },
]

const MAX_BYTES = 10 * 1024 * 1024
const ALLOWED = ['.pdf', '.docx', '.jpg', '.jpeg', '.png']

function newKey() {
  return crypto.randomUUID ? crypto.randomUUID() : String(Date.now())
}

export default function NewPost() {
  const [params] = useSearchParams()
  const navigate = useNavigate()

  const [area, setArea] = useState(params.get('area') || 'announcements')
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [link, setLink] = useState('')
  const [files, setFiles] = useState([])
  const [error, setError] = useState('')
  const [status, setStatus] = useState('')
  const [failed, setFailed] = useState(false)
  const [postId, setPostId] = useState(null)
  // Kept stable so a retry cannot make a duplicate post.
  const [idempotencyKey] = useState(newKey)

  const canSubmit = useMemo(
    () => body.trim() || title.trim() || link.trim() || files.length > 0,
    [body, title, link, files],
  )

  function pickFiles(event) {
    setError('')
    const chosen = Array.from(event.target.files || [])
    for (const file of chosen) {
      const suffix = '.' + file.name.split('.').pop().toLowerCase()
      if (!ALLOWED.includes(suffix)) {
        setError(`${file.name}: only PDF, DOCX, JPG, or PNG files are allowed.`)
        return
      }
      if (file.size > MAX_BYTES) {
        setError(`${file.name} is larger than 10 MB.`)
        return
      }
    }
    setFiles(chosen)
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setStatus('Publishing…')
    setFailed(false)
    try {
      let id = postId
      if (!id) {
        const created = await api.createPost(
          { area, title: title.trim() || null, body, link_url: link.trim() || null },
          idempotencyKey,
        )
        id = created.id
        setPostId(id)
      }
      if (files.length > 0) {
        await api.uploadFiles(id, files)
      }
      navigate(area === 'announcements' ? '/area/announcements' : `/area/${area}`)
    } catch (err) {
      setError(err.message)
      setStatus('')
      setFailed(true)
    }
  }

  return (
    <div className="narrow">
      <h2>New post</h2>
      <p className="muted">
        A new post sends a notification to students. Allowed files: PDF, DOCX, JPG, PNG. Max 10 MB.
      </p>

      <form className="card" onSubmit={submit}>
        <label>Area</label>
        <select value={area} onChange={(e) => setArea(e.target.value)} disabled={!!postId}>
          {AREAS.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label}
            </option>
          ))}
        </select>

        <label>Title (optional)</label>
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} />

        <label>Text</label>
        <textarea
          rows={6}
          value={body}
          onChange={(e) => setBody(e.target.value)}
          placeholder={
            area === 'attendance'
              ? 'Example: 22 Dec 2026 — CSE 3A — 4 students absent.'
              : 'Write the details.'
          }
        />

        <label>Link (optional)</label>
        <input value={link} onChange={(e) => setLink(e.target.value)} placeholder="https://" />

        <label>Attachments (optional)</label>
        <input type="file" multiple accept={ALLOWED.join(',')} onChange={pickFiles} />

        {error && <div className="error">{error}</div>}
        {status && !error && <p className="muted">{status}</p>}

        <button className="primary" type="submit" disabled={!canSubmit}>
          {failed ? 'Try again' : 'Publish'}
        </button>
        {failed && (
          <p className="hint">Your text is kept. Press the button again to retry the publish.</p>
        )}
      </form>
    </div>
  )
}
