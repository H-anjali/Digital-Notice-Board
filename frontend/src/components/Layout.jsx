import { useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../AuthContext'

const AREAS = [
  { key: 'attendance', label: 'Attendance' },
  { key: 'exam', label: 'Exam Info' },
  { key: 'opportunities', label: 'Opportunities' },
  { key: 'announcements', label: 'Announcements' },
]

function initials(email = '') {
  const name = email.split('@')[0] || '?'
  return name.slice(0, 2).toUpperCase()
}

export default function Layout() {
  const { user, signOut } = useAuth()
  const [unread, setUnread] = useState(0)

  useEffect(() => {
    let alive = true
    api
      .unreadCount()
      .then((r) => alive && setUnread(r.count))
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [])

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark">D</span>
          <span>
            Department Website
            <small>CSE · RGMCET</small>
          </span>
        </div>
        <div className="who">
          <span className={`badge badge-${user.role}`}>{user.role.toUpperCase()}</span>
          {user.status === 'pending' && <span className="badge badge-pending">Waiting for approval</span>}
          <span className="avatar" title={user.email}>
            {initials(user.email)}
          </span>
          <span className="email">{user.email}</span>
          <button className="link" onClick={signOut}>
            Sign out
          </button>
        </div>
      </header>

      <nav className="nav">
        <NavLink to="/" end className="navlink">
          <span className="nav-dot" />
          Noticeboard
        </NavLink>
        {AREAS.map((area) => (
          <NavLink key={area.key} to={`/area/${area.key}`} className="navlink">
            <span className="nav-dot" />
            {area.label}
          </NavLink>
        ))}
        <NavLink to="/notifications" className="navlink">
          <span className="nav-dot" />
          Notifications
          {unread > 0 && <span className="nav-count">{unread}</span>}
        </NavLink>
        {user.can_post && (
          <NavLink to="/new" className="navlink">
            <span className="nav-dot" />
            New post
          </NavLink>
        )}
        {user.role === 'hod' && (
          <NavLink to="/admin" className="navlink">
            <span className="nav-dot" />
            Faculty approval
          </NavLink>
        )}
      </nav>

      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
