import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './AuthContext'
import Layout from './components/Layout'
import Login from './pages/Login'
import Home from './pages/Home'
import Feed from './pages/Feed'
import NewPost from './pages/NewPost'
import Notifications from './pages/Notifications'
import Admin from './pages/Admin'
import AccountNotice from './pages/AccountNotice'

function Protected({ children, hodOnly = false, posterOnly = false }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (hodOnly && user.role !== 'hod') return <Navigate to="/" replace />
  if (posterOnly && !user.can_post) return <AccountNotice />
  return children
}

export default function App() {
  const { user, loading } = useAuth()
  if (loading) return <div className="center">Loading…</div>

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <Login />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Home />} />
        <Route path="area/:area" element={<Feed />} />
        <Route
          path="new"
          element={
            <Protected posterOnly>
              <NewPost />
            </Protected>
          }
        />
        <Route path="notifications" element={<Notifications />} />
        <Route
          path="admin"
          element={
            <Protected hodOnly>
              <Admin />
            </Protected>
          }
        />
        <Route path="account" element={<AccountNotice />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
