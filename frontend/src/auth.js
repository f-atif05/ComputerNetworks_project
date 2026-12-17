import { reactive } from 'vue'
import { api } from './api'

export const auth = reactive({ user: null, loaded: false })

export async function loadUser() {
  try { auth.user = await api('/auth/me') } catch (e) { auth.user = null }
  auth.loaded = true
}

export async function logout() {
  try { await api('/auth/logout', { method: 'POST' }) } catch (e) { /* ignore */ }
  auth.user = null
}