import { useAuth } from '../AuthContext'

export default function AccountNotice() {
  const { user } = useAuth()

  if (!user) return null

  if (user.role === 'faculty' && user.status === 'pending') {
    return (
      <div className="narrow">
        <div className="card">
          <h2>Waiting for approval</h2>
          <p>
            You can read department posts now. The HOD must approve your faculty account before you
            can post. Ask the HOD to open the faculty approval screen.
          </p>
        </div>
      </div>
    )
  }

  if (user.status === 'blocked') {
    return (
      <div className="narrow">
        <div className="card">
          <h2>Account blocked</h2>
          <p>Contact the HOD or College IT to review this account.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="narrow">
      <div className="card">
        <h2>Students cannot post</h2>
        <p>You can read every department post and notification.</p>
      </div>
    </div>
  )
}
