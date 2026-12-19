/**
 * API Client Configuration
 *
 * Configures the @hey-api/client-fetch client with:
 * - Base URL from environment
 * - JWT auth interceptor
 * - CSRF token interceptor (for Django)
 * - 401 session renewal interceptor (refresh token cookie)
 *
 */

import { client } from './generated/client.gen'
import { API_URL } from '@/shared/utils/api-url'
import { clearTokens, getAccessToken, setAccessToken } from './token-storage'

/** Fired when the session can't be renewed; the auth adapter signs the user out. */
export const AUTH_EXPIRED_EVENT = 'auth:expired'

const REFRESH_PATH = '/api/auth/refresh/'

// Configure the client the generated hooks call, so every request they make
// carries the token. `npx openapi-ts` regenerates client.gen.ts; this
// configuration is applied to it at startup, so it survives every sync.
client.setConfig({ baseUrl: API_URL })

// Auth interceptor — attach JWT to every request
client.interceptors.request.use((request) => {
  const accessToken = getAccessToken()
  if (accessToken) {
    request.headers.set('Authorization', `Bearer ${accessToken}`)
  }
  return request
})

// CSRF interceptor — Django requires this for non-GET requests
client.interceptors.request.use((request) => {
  const csrfToken = document.cookie
    .split('; ')
    .find((row) => row.startsWith('csrftoken='))
    ?.split('=')[1]

  if (csrfToken) {
    request.headers.set('X-CSRFToken', csrfToken)
  }
  return request
})

// Token refresh — concurrent callers share one in-flight request
let refreshPromise: Promise<boolean> | null = null

async function requestNewTokens(): Promise<boolean> {
  try {
    // The browser attaches the httpOnly refresh cookie; the server replaces it.
    const response = await fetch(`${API_URL}${REFRESH_PATH}`, {
      method: 'POST',
      credentials: 'include',
    })

    if (!response.ok) return false

    const data = await response.json()
    setAccessToken(data.access)
    return true
  } catch {
    return false
  }
}

/**
 * Renew the session from the refresh cookie. Resolves false if that fails.
 *
 * Tabs share one cookie but not one in-flight request, and every renewal
 * replaces the token, so two tabs renewing at once would present the same
 * token and one would be signed out. A browser-wide lock makes them take
 * turns: the second tab then sends the cookie the first one just received.
 */
export function refreshAccessToken(): Promise<boolean> {
  refreshPromise ??= withRefreshLock(requestNewTokens).finally(() => {
    refreshPromise = null
  })
  return refreshPromise
}

function withRefreshLock(task: () => Promise<boolean>): Promise<boolean> {
  return typeof navigator !== 'undefined' && navigator.locks
    ? navigator.locks.request('auth-refresh', task)
    : task()
}

// 401 interceptor — try to renew the session; sign out if that fails
client.interceptors.response.use(async (response) => {
  if (response.status === 401 && !response.url.includes(REFRESH_PATH)) {
    const refreshed = await refreshAccessToken()
    if (!refreshed) {
      clearTokens()
      window.dispatchEvent(new CustomEvent(AUTH_EXPIRED_EVENT))
    }
  }
  return response
})
