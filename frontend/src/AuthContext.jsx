import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import {
  GoogleAuthProvider,
  createUserWithEmailAndPassword,
  onIdTokenChanged,
  sendEmailVerification,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut as firebaseSignOut,
  updateProfile,
} from 'firebase/auth'
import { api, setToken } from './api'
import { auth, firebaseConfigured, googleSignInEnabled } from './firebase'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [config, setConfig] = useState(null)
  const [configError, setConfigError] = useState('')
  const [authError, setAuthError] = useState('')
  const [loading, setLoading] = useState(true)

  // True while a new account is made. The first session check is skipped then,
  // because the email is not verified yet and the server would refuse it.
  const signingUp = useRef(false)

  // Sign-in mode: 'dev' (no Firebase keys needed), 'firebase', or 'unconfigured'.
  const mode = config?.dev_auth ? 'dev' : firebaseConfigured ? 'firebase' : 'unconfigured'

  useEffect(() => {
    let alive = true
    let unsubscribe = () => {}

    ;(async () => {
      let cfg
      try {
        cfg = await api.authConfig()
      } catch (err) {
        if (alive) {
          setConfigError(err.message)
          setLoading(false)
        }
        return
      }
      if (!alive) return
      setConfig(cfg)

      if (cfg.dev_auth) {
        // Dev sign-in keeps the token in the browser. Restore the session.
        try {
          setUser(await api.me())
        } catch {
          setToken(null)
        }
        if (alive) setLoading(false)
        return
      }

      if (!firebaseConfigured) {
        setLoading(false)
        return
      }

      // Firebase mode: the SDK owns the session. Each token, new or refreshed,
      // is sent to the backend, which assigns the role and returns the user.
      unsubscribe = onIdTokenChanged(auth, async (fbUser) => {
        if (!fbUser) {
          setToken(null)
          setUser(null)
          setLoading(false)
          return
        }
        if (signingUp.current) {
          setToken(null)
          setUser(null)
          setLoading(false)
          return
        }
        try {
          setToken(await fbUser.getIdToken())
          const me = await api.session()
          if (!alive) return
          setUser(me)
          setAuthError('')
        } catch (err) {
          if (!alive) return
          setToken(null)
          setUser(null)
          setAuthError(err.message)
          // The address was denied, or the account is blocked. End the Firebase session.
          await firebaseSignOut(auth)
        } finally {
          if (alive) setLoading(false)
        }
      })
    })()

    return () => {
      alive = false
      unsubscribe()
    }
  }, [])

  const signInWithEmail = useCallback(async (email, displayName) => {
    const res = await api.devLogin(email, displayName)
    setToken(res.access_token)
    setUser(res.user)
    return res.user
  }, [])

  const signInWithPassword = useCallback(async (email, password) => {
    setAuthError('')
    await signInWithEmailAndPassword(auth, email.trim(), password)
  }, [])

  const signUpWithPassword = useCallback(async (email, password, displayName) => {
    setAuthError('')
    signingUp.current = true
    try {
      const cred = await createUserWithEmailAndPassword(auth, email.trim(), password)
      if (displayName) await updateProfile(cred.user, { displayName })
      // The server only accepts verified addresses.
      await sendEmailVerification(cred.user)
    } finally {
      await firebaseSignOut(auth).catch(() => {})
      signingUp.current = false
      setToken(null)
      setUser(null)
      setAuthError('')
    }
  }, [])

  const signInWithGoogle = useCallback(async () => {
    setAuthError('')
    const provider = new GoogleAuthProvider()
    if (config?.college_domain) provider.setCustomParameters({ hd: config.college_domain })
    await signInWithPopup(auth, provider)
  }, [config])

  const sendResetEmail = useCallback(async (email) => {
    await sendPasswordResetEmail(auth, email.trim())
  }, [])

  const signOut = useCallback(async () => {
    setToken(null)
    setUser(null)
    if (auth) await firebaseSignOut(auth).catch(() => {})
  }, [])

  const refresh = useCallback(async () => {
    const me = await api.me()
    setUser(me)
    return me
  }, [])

  return (
    <AuthContext.Provider
      value={{
        user,
        config,
        mode,
        loading,
        configError,
        authError,
        googleSignInEnabled,
        signInWithEmail,
        signInWithPassword,
        signUpWithPassword,
        signInWithGoogle,
        sendResetEmail,
        signOut,
        refresh,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
