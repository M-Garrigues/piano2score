// Utilisateur connecté (GET /api/me).
import { api, ApiError, onUnauthenticated, type Me } from './api'

export const session = $state<{ me: Me | null; loaded: boolean }>({ me: null, loaded: false })

export async function loadMe(): Promise<void> {
  try {
    session.me = await api<Me>('GET', '/me')
  } catch (e) {
    if (!(e instanceof ApiError) || e.status !== 401) throw e
    session.me = null
  } finally {
    session.loaded = true
  }
}

onUnauthenticated.fn = () => {
  session.me = null
}
