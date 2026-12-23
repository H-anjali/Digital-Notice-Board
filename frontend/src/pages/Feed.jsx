import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, downloadAttachment } from '../api'
import { useAuth } from '../AuthContext'
import PostCard from '../components/PostCard'

const AREAS = [
  { key: 'attendance', label: 'Attendance', note: 'Date, class, and number absent as free text.' },
  { key: 'exam', label: 'Exam Information', note: 'Exam dates, fees, seating plans.' },
  { key: 'opportunities', label: 'Opportunities', note: 'Internships, hackathons, scholarships.' },
  { key: 'announcements', label: 'Announcements', note: 'Class changes, venues, reminders.' },
]

export default function Feed() {
  const { area } = useParams()
  const { user } = useAuth()
  const [posts, setPosts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  const activeArea = area || 'attendance'

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      setPosts(await api.posts(activeArea))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [activeArea])

  useEffect(() => {
    load()
  }, [load])

  async function remove(post) {
    try {
      await api.deletePost(post.id)
      setPosts((old) => old.filter((p) => p.id !== post.id))
    } catch (err) {
      setError(err.message)
    }
  }

  async function pin(post) {
    setBusyId(post.id)
    setError('')
    try {
      const updated = await api.pinPost(post.id, !post.pinned)
      setPosts((old) => old.map((p) => (p.id === updated.id ? updated : p)))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  const info = AREAS.find((a) => a.key === activeArea)

  return (
    <div>
      <div className="pagehead">
        <div>
          <h2>{info?.label}</h2>
          <p className="muted">{info?.note}</p>
        </div>
        {user.can_post && (
          <Link className="button primary" to={`/new?area=${activeArea}`}>
            New post
          </Link>
        )}
      </div>

      {error && <div className="error">{error}</div>}
      {loading && <p className="muted">Loading…</p>}
      {!loading && posts.length === 0 && <p className="empty">No posts in this area yet.</p>}

      <div className="posts">
        {posts.map((post) => (
          <PostCard
            key={post.id}
            post={post}
            canChange={user.role === 'hod' || (post.author_id === user.id && user.can_post)}
            onPin={user.role === 'hod' || (post.author_id === user.id && user.can_post) ? () => pin(post) : undefined}
            pinBusy={busyId === post.id}
            onDelete={() => remove(post)}
            onSaved={(updated) =>
              setPosts((old) => old.map((p) => (p.id === updated.id ? updated : p)))
            }
            onDownload={downloadAttachment}
          />
        ))}
      </div>
    </div>
  )
}
