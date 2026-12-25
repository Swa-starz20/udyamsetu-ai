import { afterEach, expect, test, vi } from 'vitest'
import { ApiError, request } from './api'

afterEach(() => vi.unstubAllGlobals())

test('same-origin mutation uses the readable CSRF cookie and JSON only', async () => {
  vi.stubGlobal('document', { cookie: 'preference=1; udyam_csrf=bounded-test-token' })
  const fetch = vi.fn(async () => new Response('{"ok":true}', { status: 200 }))
  vi.stubGlobal('fetch', fetch)
  await expect(request('/ventures', 'POST', { name: 'Synthetic venture' })).resolves.toEqual({ ok: true })
  expect(fetch).toHaveBeenCalledWith('/api/v1/ventures', {
    method: 'POST', credentials: 'same-origin', body: '{"name":"Synthetic venture"}',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json', 'X-CSRF-Token': 'bounded-test-token' },
  })
})

test('server errors stay bounded to display-safe fields', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(
    '{"detail":"invalid_input","issues":[{"field":"body.amount","input":"ignored"}]}', { status: 422 },
  )))
  await expect(request('/ventures')).rejects.toMatchObject({
    constructor: ApiError, status: 422, code: 'invalid_input', issues: ['amount'],
  })
})
