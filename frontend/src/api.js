import { freshIdToken } from './firebase'

const TOKEN_KEY = 'dept_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

async function request(path, { method = 'GET', body, form, headers = {} } = {}, canRetry = true) {
  const token = getToken()
  const allHeaders = { ...headers }
  if (token) allHeaders.Authorization = `Bearer ${token}`

  let payload = body
  if (body && !(body instanceof FormData)) {
    allHeaders['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  const res = await fetch(`/api${path}`, { method, headers: allHeaders, body: payload })

  // A Firebase ID token lives for one hour. On 401, ask the SDK for a fresh
  // token once, then repeat the request.
  if (res.status === 401 && canRetry) {
    const fresh = await freshIdToken()
    if (fresh) {
      setToken(fresh)
      return request(path, { method, body, form, headers }, false)
    }
  }

  if (res.status === 204) return null
  const isJson = (res.headers.get('content-type') || '').includes('application/json')
  const data = isJson ? await res.json() : null

  if (!res.ok) {
    const detail = data?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join(', ')
          : 'Something went wrong. Try again.'
    throw new ApiError(message, res.status)
  }
  return data
}

export const api = {
  authConfig: () => request('/auth/config'),
  devLogin: (email, displayName) =>
    request('/auth/dev-login', { method: 'POST', body: { email, display_name: displayName } }),
  session: () => request('/auth/session', { method: 'POST' }),
  me: () => request('/auth/me'),

  posts: (area) => request(`/posts${area ? `?area=${area}` : ''}`),
  boardPosts: () => request('/posts?limit=100'),
  pinPost: (id, pinned) => request(`/posts/${id}/pin`, { method: 'POST', body: { pinned } }),
  post: (id) => request(`/posts/${id}`),
  createPost: (data, idempotencyKey) =>
    request('/posts', {
      method: 'POST',
      body: data,
      headers: idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : {},
    }),
  updatePost: (id, data) => request(`/posts/${id}`, { method: 'PATCH', body: data }),
  deletePost: (id) => request(`/posts/${id}`, { method: 'DELETE' }),
  uploadFiles: (postId, files) => {
    const form = new FormData()
    for (const file of files) form.append('files', file)
    return request(`/posts/${postId}/attachments`, { method: 'POST', body: form })
  },
  attachmentUrl: (id) => `/api/attachments/${id}`,

  notifications: () => request('/notifications'),
  unreadCount: () => request('/notifications/unread-count'),
  markAllRead: () => request('/notifications/read-all', { method: 'POST' }),
  markRead: (id) => request(`/notifications/${id}/read`, { method: 'POST' }),

  faculty: () => request('/admin/faculty'),
  approveFaculty: (id) => request(`/admin/faculty/${id}/approve`, { method: 'POST' }),
  blockFaculty: (id) => request(`/admin/faculty/${id}/block`, { method: 'POST' }),
}

// Files that need the session token cannot use a plain link. Fetch and open.
export async function downloadAttachment(id, fileName) {
  let res = await fetch(`/api/attachments/${id}`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  })
  if (res.status === 401) {
    const fresh = await freshIdToken()
    if (fresh) {
      setToken(fresh)
      res = await fetch(`/api/attachments/${id}`, {
        headers: { Authorization: `Bearer ${fresh}` },
      })
    }
  }
  if (!res.ok) throw new ApiError('This file is no longer available.', res.status)
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  link.click()
  URL.revokeObjectURL(url)
}
