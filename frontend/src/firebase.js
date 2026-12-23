// Firebase web SDK setup. The keys come from frontend/.env (VITE_ prefix).
// If the keys are missing the module stays inert, and the sign-in page shows
// a setup message instead of a broken form.
import { initializeApp } from 'firebase/app'
import { getAuth } from 'firebase/auth'

const env = import.meta.env

const firebaseConfig = {
  apiKey: env.VITE_FIREBASE_API_KEY,
  authDomain: env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: env.VITE_FIREBASE_PROJECT_ID,
  appId: env.VITE_FIREBASE_APP_ID,
  storageBucket: env.VITE_FIREBASE_STORAGE_BUCKET || undefined,
  messagingSenderId: env.VITE_FIREBASE_MESSAGING_SENDER_ID || undefined,
}

export const firebaseConfigured = Boolean(
  firebaseConfig.apiKey && firebaseConfig.authDomain && firebaseConfig.projectId && firebaseConfig.appId,
)

export const auth = firebaseConfigured ? getAuth(initializeApp(firebaseConfig)) : null

// Google sign-in is optional. Some colleges use Google Workspace accounts.
export const googleSignInEnabled = String(env.VITE_FIREBASE_GOOGLE_SIGN_IN || '').toLowerCase() === 'true'

/** Get a fresh ID token, or null when no user is signed in. */
export async function freshIdToken(force = true) {
  if (!auth || !auth.currentUser) return null
  try {
    return await auth.currentUser.getIdToken(force)
  } catch {
    return null
  }
}
