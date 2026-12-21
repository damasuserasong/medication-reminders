import { AUTH_EXPIRED_EVENT, refreshAccessToken } from '@/api/client'
import { clearTokens, getAccessToken } from '@/api/token-storage'
import { parseApiError } from '@/shared/utils/api-error'
import { API_URL } from '@/shared/utils/api-url'

export async function authedFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const send = () =>
    fetch(`${API_URL}${path}`, {
      ...options,
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        ...(getAccessToken() ? { Authorization: `Bearer ${getAccessToken()}` } : {}),
        ...(options.headers || {}),
      },
    })

  let response = await send()
  if (response.status === 401) {
    const renewed = await refreshAccessToken()
    if (renewed) {
      response = await send()
    } else {
      clearTokens()
      window.dispatchEvent(new CustomEvent(AUTH_EXPIRED_EVENT))
    }
  }

  if (response.status === 204) {
    return undefined as T
  }

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const parsed = parseApiError({ status: response.status, error: data })
    const fieldMessages = Object.entries(parsed.fieldErrors)
      .map(([field, msgs]) => `${field}: ${msgs.join(', ')}`)
      .join('. ')
    throw new Error(fieldMessages ? `${parsed.message} ${fieldMessages}` : parsed.message)
  }

  return data as T
}
