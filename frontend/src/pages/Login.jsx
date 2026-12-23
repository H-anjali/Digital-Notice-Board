import { useState } from 'react'
import { useAuth } from '../AuthContext'

// Firebase error codes turned into short messages for the user.
function friendlyError(err) {
  const code = err?.code || ''
  switch (code) {
    case 'auth/invalid-credential':
    case 'auth/wrong-password':
    case 'auth/user-not-found':
      return 'The email or password is not correct. Check it and try again.'
    case 'auth/invalid-email':
      return 'Enter a valid email address.'
    case 'auth/missing-password':
      return 'Enter your password.'
    case 'auth/weak-password':
      return 'Use a password with 6 characters or more.'
    case 'auth/email-already-in-use':
      return 'An account with this email already exists. Sign in, or use Forgot password.'
    case 'auth/too-many-requests':
      return 'Too many tries. Wait a few minutes and try again.'
    case 'auth/user-disabled':
      return 'This account is disabled. Contact the HOD or College IT.'
    case 'auth/operation-not-allowed':
      return 'Email and password sign-in is off in the Firebase project. Turn it on in the Firebase console.'
    case 'auth/popup-closed-by-user':
    case 'auth/cancelled-popup-request':
      return ''
    case 'auth/unauthorized-domain':
      return 'This website address is not allowed in the Firebase project. Add it to the authorized domains.'
    default:
      return err?.message || 'Sign-in failed. Try again.'
  }
}

// Sign-up is open to college addresses only. The server checks this again.
function collegeEmail(email, domain) {
  if (!domain) return true
  return email.trim().toLowerCase().endsWith('@' + domain.toLowerCase())
}

function GoogleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true">
      <path
        fill="#EA4335"
        d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.9 2.4 30.4 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.2C12.4 13.1 17.7 9.5 24 9.5z"
      />
      <path
        fill="#4285F4"
        d="M46.1 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.4c-.5 2.9-2.1 5.3-4.6 6.9l7.5 5.8c4.4-4.1 6.8-10.1 6.8-17.2z"
      />
      <path
        fill="#FBBC05"
        d="M10.5 28.6c-.5-1.5-.8-3-.8-4.6s.3-3.1.8-4.6l-7.9-6.2C1 16.4 0 20.1 0 24s1 7.6 2.6 10.8l7.9-6.2z"
      />
      <path
        fill="#34A853"
        d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.5-5.8c-2.1 1.4-4.8 2.3-8.4 2.3-6.3 0-11.6-3.6-13.5-8.9l-7.9 6.2C6.5 42.6 14.6 48 24 48z"
      />
    </svg>
  )
}

export default function Login() {
  const {
    mode,
    config,
    authError,
    googleSignInEnabled,
    signInWithEmail,
    signInWithPassword,
    signUpWithPassword,
    signInWithGoogle,
    sendResetEmail,
  } = useAuth()

  const [screen, setScreen] = useState('signin') // 'signin' | 'signup' | 'reset'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  function go(next) {
    setScreen(next)
    setError('')
    setNotice('')
    setPassword('')
    setConfirm('')
  }

  async function run(action, after) {
    setError('')
    setNotice('')
    setBusy(true)
    try {
      await action()
      if (after) setNotice(after)
    } catch (err) {
      setError(friendlyError(err))
    } finally {
      setBusy(false)
    }
  }

  function onSignUp(event) {
    event.preventDefault()
    if (!collegeEmail(email, config?.college_domain)) {
      setNotice('')
      setError(
        `Use your college email. It must end with @${config.college_domain}.`,
      )
      return
    }
    if (password !== confirm) {
      setNotice('')
      setError('The two passwords are not the same.')
      return
    }
    run(async () => {
      await signUpWithPassword(email, password, name.trim() || null)
      setScreen('signin')
      setPassword('')
      setConfirm('')
    }, `Account created. We sent a verification link to ${email.trim()}. Open that link, then sign in.`)
  }

  function onSubmit(event) {
    event.preventDefault()
    if (mode === 'dev') {
      run(() => signInWithEmail(email.trim(), name.trim() || null))
      return
    }
    if (screen === 'signup') {
      onSignUp(event)
      return
    }
    if (screen === 'reset') {
      run(
        () => sendResetEmail(email),
        'The password reset email is sent. Open the link in that email to set a new password.',
      )
      return
    }
    run(() => signInWithPassword(email, password))
  }

  const shownError = error || authError
  const title =
    screen === 'signup'
      ? 'Create your account'
      : screen === 'reset'
        ? 'Reset your password'
        : 'Welcome back'
  const lead =
    screen === 'signup'
      ? 'Use your college email. You will get a link to check that the email is yours.'
      : screen === 'reset'
        ? 'We send a link to your college email.'
        : 'Sign in with your college account to see the noticeboard.'

  return (
    <div className="login">
      <div className="login-shell">
        <aside className="login-hero">
          <div className="hero-brand">
            <span className="brand-mark">D</span>
            <span>CSE Department</span>
          </div>
          <div>
            <h1>One place for every department update.</h1>
            <p>Attendance, exams, opportunities, and announcements — all in one feed.</p>
            <ul className="hero-points">
              <li>
                <span className="dot">✓</span> Instant notices for every post
              </li>
              <li>
                <span className="dot">✓</span> Files and links in one place
              </li>
              <li>
                <span className="dot">✓</span> Role-based posting, safe by design
              </li>
            </ul>
          </div>
          <p className="hint hero-note">Department Website · RGMCET</p>
        </aside>

        <div className="login-card">
          <header className="auth-head">
            <span className="auth-eyebrow">
              {screen === 'signup' ? 'New account' : screen === 'reset' ? 'Account help' : 'Sign in'}
            </span>
            <h1>{title}</h1>
            <p className="muted">{lead}</p>
          </header>

          {mode === 'unconfigured' ? (
            <div className="error">
              Sign-in is not set up. The server has real sign-in on, but the website has no Firebase
              keys. Add <code>VITE_FIREBASE_API_KEY</code>, <code>VITE_FIREBASE_AUTH_DOMAIN</code>,{' '}
              <code>VITE_FIREBASE_PROJECT_ID</code> and <code>VITE_FIREBASE_APP_ID</code> to{' '}
              <code>frontend/.env</code>, then restart the dev server.
            </div>
          ) : (
            <>
              <form className="auth-form" onSubmit={onSubmit}>
                {mode === 'firebase' && screen === 'signup' && (
                  <div className="field">
                    <label htmlFor="name">Full name (optional)</label>
                    <input
                      id="name"
                      autoComplete="name"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Your name"
                    />
                  </div>
                )}

                <div className="field">
                  <label htmlFor="email">College email</label>
                  <input
                    id="email"
                    type="email"
                    autoComplete="username"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder={
                      config?.college_domain ? `name@${config.college_domain}` : 'name@college.edu'
                    }
                    required
                  />
                </div>

                {mode === 'dev' && (
                  <div className="field">
                    <label htmlFor="name">Name (optional)</label>
                    <input
                      id="name"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Your name"
                    />
                  </div>
                )}

                {mode === 'firebase' && screen !== 'reset' && (
                  <div className="field">
                    <div className="field-row">
                      <label htmlFor="password">Password</label>
                      {screen === 'signin' && (
                        <button
                          type="button"
                          className="link field-link"
                          onClick={() => go('reset')}
                        >
                          Forgot password?
                        </button>
                      )}
                    </div>
                    <input
                      id="password"
                      type="password"
                      autoComplete={screen === 'signup' ? 'new-password' : 'current-password'}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder={screen === 'signup' ? 'At least 6 characters' : 'Your password'}
                      required
                    />
                  </div>
                )}

                {mode === 'firebase' && screen === 'signup' && (
                  <div className="field">
                    <label htmlFor="confirm">Password again</label>
                    <input
                      id="confirm"
                      type="password"
                      autoComplete="new-password"
                      value={confirm}
                      onChange={(e) => setConfirm(e.target.value)}
                      placeholder="Type the same password"
                      required
                    />
                  </div>
                )}

                {shownError && (
                  <div className="error" role="alert">
                    {shownError}
                  </div>
                )}
                {notice && (
                  <div className="notice" role="status">
                    {notice}
                  </div>
                )}

                <button className="primary auth-submit" disabled={busy} type="submit">
                  {busy
                    ? 'Please wait…'
                    : screen === 'reset'
                      ? 'Send reset link'
                      : screen === 'signup'
                        ? 'Create account'
                        : 'Sign in'}
                </button>
              </form>

              {mode === 'dev' && (
                <div className="auth-extra">
                  <p className="hint">
                    Development sign-in. The server has DEV_AUTH on, so no password is needed. Turn
                    DEV_AUTH off and set the Firebase values to use real college accounts.
                  </p>
                </div>
              )}

              {mode === 'firebase' && screen === 'signin' && (
                <div className="auth-extra">
                  {googleSignInEnabled && (
                    <>
                      <div className="or">
                        <span>or</span>
                      </div>
                      <button
                        type="button"
                        className="google"
                        disabled={busy}
                        onClick={() => run(() => signInWithGoogle())}
                      >
                        <GoogleIcon />
                        Continue with Google
                      </button>
                    </>
                  )}
                  <p className="auth-switch">
                    New to the department?{' '}
                    <button type="button" className="link" onClick={() => go('signup')}>
                      Create an account
                    </button>
                  </p>
                  <p className="hint auth-hint">
                    Students read posts. Faculty can post after the HOD approves the account.
                  </p>
                </div>
              )}

              {mode === 'firebase' && screen === 'signup' && (
                <div className="auth-extra">
                  <p className="auth-switch">
                    Already have an account?{' '}
                    <button type="button" className="link" onClick={() => go('signin')}>
                      Sign in
                    </button>
                  </p>
                  <p className="hint auth-hint">
                    New faculty accounts wait for HOD approval before they can post. Student
                    accounts work at once.
                  </p>
                </div>
              )}

              {mode === 'firebase' && screen === 'reset' && (
                <div className="auth-extra">
                  <p className="auth-switch">
                    Remember your password?{' '}
                    <button type="button" className="link" onClick={() => go('signin')}>
                      Back to sign in
                    </button>
                  </p>
                  <p className="hint auth-hint">
                    We send a reset link to your college email. The link works one time.
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
