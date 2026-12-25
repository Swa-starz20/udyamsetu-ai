export class ApiError extends Error {
  constructor(public status: number, public code: string, public issues: string[] = []) { super(code) }
}

export function csrfToken() {
  return document.cookie.split('; ').find(cookie => cookie.startsWith('udyam_csrf='))?.split('=')[1] ?? ''
}

export async function request<T>(path: string, method = 'GET', data?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (method !== 'GET') headers['X-CSRF-Token'] = csrfToken()
  if (data !== undefined) headers['Content-Type'] = 'application/json'
  const response = await fetch('/api/v1' + path, {
    method, headers, credentials: 'same-origin', body: data === undefined ? undefined : JSON.stringify(data),
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new ApiError(response.status, error.detail ?? 'request_failed', error.issues?.map(
      (item: { field: string; category: string }) => item.field.replace(/^body\./, ''),
    ))
  }
  return response.json() as Promise<T>
}
