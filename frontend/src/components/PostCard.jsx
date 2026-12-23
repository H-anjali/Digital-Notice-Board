import { useState } from 'react'
import { api } from '../api'

function when(iso) {
  return new Date(iso).toLocaleString()
}

function initials(name = '') {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

export default function PostCard({ post, canChange, onDelete, onDownload, onSaved, onPin, pinBusy }) {
  const [editing, setEditing] = useState(false)
  const [body, setBody] = useState(post.body)
  const [title, setTitle] = useState(post.title || '')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [confirmDel, setConfirmDel] = useState(false)

  async function save() {
    setBusy(true)
    setError('')
    try {
      const updated = await api.updatePost(post.id, { title: title || null, body })
      setEditing(false)
      onSaved?.(updated)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <article className="card post">
      <div className="post-head">
        <div className="post-author">
          <span className="avatar">{initials(post.author_name) || '?'}</span>
          <div>
            <strong>{post.author_name}</strong>{' '}
            <span className="badge badge-small">{post.author_role}</span>
            <div className="muted small">
              {when(post.created_at)}
              {post.updated_at !== post.created_at && ` · updated ${when(post.updated_at)}`}
            </div>
          </div>
        </div>
                    <div className="post-tags">
              {post.pinned && <span className="pin-badge">📌 Pinned</span>}
              <span className={`area-tag area-${post.area}`}>{post.area.replace('_', ' ')}</span>
            </div>
      </div>

      {editing ? (
        <div className="editbox">
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Title" />
          <textarea rows={5} value={body} onChange={(e) => setBody(e.target.value)} />
          {error && <div className="error">{error}</div>}
          <div className="row">
            <button className="primary" onClick={save} disabled={busy}>
              {busy ? 'Saving…' : 'Save'}
            </button>
            <button className="link" onClick={() => setEditing(false)}>
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <>
          {post.title && <h3>{post.title}</h3>}
          {post.body && <p className="body">{post.body}</p>}
          {post.link_url && (
            <a href={post.link_url} target="_blank" rel="noreferrer" className="link">
              {post.link_url}
            </a>
          )}

          {post.attachments.length > 0 && (
            <ul className="attachments">
              {post.attachments.map((att) => (
                <li key={att.id}>
                  {att.available ? (
                    <button className="link" onClick={() => onDownload(att.id, att.file_name)}>
                      {att.file_name}
                    </button>
                  ) : (
                    <span className="muted">
                      {att.file_name} — <em>no longer available</em>
                    </span>
                  )}
                  <span className="muted small">{(att.size_bytes / 1024).toFixed(0)} KB</span>
                </li>
              ))}
            </ul>
          )}

          {canChange && (
            <div className="row post-actions">
              <button className="link" onClick={() => setEditing(true)}>
                Edit
              </button>
              {onPin && (
                <button className="link" onClick={onPin} disabled={pinBusy}>
                  {post.pinned ? 'Unpin' : '📌 Pin'}
                </button>
              )}
              {confirmDel ? (
                <span className="confirm-row">
                  <button className="link danger" onClick={onDelete}>
                    Yes, delete
                  </button>
                  <button className="link" onClick={() => setConfirmDel(false)}>
                    Cancel
                  </button>
                </span>
              ) : (
                <button className="link danger" onClick={() => setConfirmDel(true)}>
                  Delete
                </button>
              )}
            </div>
          )}
        </>
      )}
    </article>
  )
}
