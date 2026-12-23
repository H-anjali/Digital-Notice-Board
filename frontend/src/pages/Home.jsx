import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, downloadAttachment } from '../api'
import { useAuth } from '../AuthContext'

const AREA_LABELS = {
  attendance: 'Attendance',
  exam: 'Exam Info',
  opportunities: 'Opportunities',
  announcements: 'Announcements',
}

function when(iso) {
  return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
}

function NoteCard({ post, canChange, expanded, onToggle, onPin, onDelete, busy }) {
  const [confirmDel, setConfirmDel] = useState(false)
  return (
    <article
      className={`note note-${post.area}${post.pinned ? ' note-pinned' : ''}${expanded ? ' note-open' : ''}`}
    >
      <span className="note-tape" aria-hidden="true" />
      <header className="note-head">
        <span className={`note-area note-area-${post.area}`}>{AREA_LABELS[post.area] || post.area}</span>
        {post.pinned && <span className="note-pin-tag">📌 Important</span>}
      </header>

      {post.title && <h3 className="note-title">{post.title}</h3>}
      {post.body && (
        <p className={`note-body${expanded ? '' : ' note-clamp'}`}>{post.body}</p>
      )}

      {expanded && post.link_url && (
        <a href={post.link_url} target="_blank" rel="noreferrer" className="note-link">
          {post.link_url}
        </a>
      )}

      {expanded && post.attachments.length > 0 && (
        <ul className="note-files">
          {post.attachments.map((att) => (
            <li key={att.id}>
              {att.available ? (
                <button className="link" onClick={() => downloadAttachment(att.id, att.file_name)}>
                  📎 {att.file_name}
                </button>
              ) : (
                <span className="muted">
                  {att.file_name} — <em>no longer available</em>
                </span>
              )}
            </li>
          ))}
        </ul>
      )}

      <footer className="note-foot">
        <span className="note-meta">
          {post.author_name} · {when(post.created_at)}
        </span>
        <div className="note-actions">
          {(post.body.length > 160 || post.attachments.length > 0 || post.link_url) && (
            <button className="link" onClick={onToggle}>
              {expanded ? 'Less' : 'Read more'}
            </button>
          )}
          {canChange && (
            <button className="link" onClick={onPin} disabled={busy}>
              {post.pinned ? 'Unpin' : 'Pin'}
            </button>
          )}
          {canChange &&
            (confirmDel ? (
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
            ))}
        </div>
      </footer>
    </article>
  )
}

export default function Home() {
  const { user } = useAuth()
  const [posts, setPosts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [openId, setOpenId] = useState(null)
  const [busyId, setBusyId] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setPosts(await api.boardPosts())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const canChange = (post) =>
    user.role === 'hod' || (post.author_id === user.id && user.can_post)

  async function pin(post) {
    setBusyId(post.id)
    setError('')
    try {
      const updated = await api.pinPost(post.id, !post.pinned)
      setPosts((old) =>
        updated.pinned
          ? old.map((p) => (p.id === updated.id ? updated : p))
          : old.filter((p) => p.id !== updated.id),
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  async function remove(post) {
    try {
      await api.deletePost(post.id)
      setPosts((old) => old.filter((p) => p.id !== post.id))
    } catch (err) {
      setError(err.message)
    }
  }

  const pinned = posts
    .filter((p) => p.pinned)
    .sort((a, b) => new Date(b.pinned_at || b.created_at) - new Date(a.pinned_at || a.created_at))

  return (
    <div className="board-page">
      <div className="pagehead board-head">
        <div>
          <h2>Noticeboard</h2>
          <p className="muted">Only important notices pinned by faculty and HOD.</p>
        </div>
        {user.can_post && (
          <Link className="button primary" to="/new">
            + New notice
          </Link>
        )}
      </div>

      {error && <div className="error">{error}</div>}
      {loading && <p className="muted">Loading…</p>}

      {!loading && pinned.length === 0 && (
        <p className="empty">
          No notices are pinned yet. Faculty and HOD can pin a notice from its area page.
        </p>
      )}

      {pinned.length > 0 && (
        <div className="board-grid">
          {pinned.map((post) => (
            <NoteCard
              key={post.id}
              post={post}
              canChange={canChange(post)}
              expanded={openId === post.id}
              onToggle={() => setOpenId(openId === post.id ? null : post.id)}
              onPin={() => pin(post)}
              onDelete={() => remove(post)}
              busy={busyId === post.id}
            />
          ))}
        </div>
      )}
    </div>
  )
}
