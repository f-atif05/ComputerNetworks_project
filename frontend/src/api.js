// Relative URLs only: Vite proxies /api in dev, Nginx does it on the VMs.
export async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch('/api/v1' + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
    credentials: 'same-origin',
  })
  let json = null
  try { json = await res.json() } catch (e) { /* no body */ }
  if (!res.ok) {
    const msg = (json && json.message) || 'Request failed'
    const detail = ((json && json.errors) || []).map(e => `${e.field}: ${e.message}`).join('; ')
    const err = new Error(detail ? `${msg} - ${detail}` : msg)
    err.status = res.status
    throw err
  }
  return json.data
}