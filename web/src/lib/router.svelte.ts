// Routeur minimal sur l'History API : `route.path`, `route.query`, `navigate()`, liens <a href> interceptés.

export const route = $state({ path: location.pathname, query: new URLSearchParams(location.search) })

function sync() {
  route.path = location.pathname
  route.query = new URLSearchParams(location.search)
}

export function navigate(to: string, replace = false) {
  if (to === location.pathname + location.search) return
  history[replace ? 'replaceState' : 'pushState'](null, '', to)
  sync()
  window.scrollTo(0, 0)
}

/** `match('/ligues/:lid', path)` → `{lid: '…'}` ou null. */
export function match(pattern: string, path: string): Record<string, string> | null {
  const p = pattern.split('/')
  const s = path.replace(/\/+$/, '').split('/')
  if (path === '/') return pattern === '/' ? {} : null
  if (p.length !== s.length) return null
  const out: Record<string, string> = {}
  for (let i = 0; i < p.length; i++) {
    if (p[i].startsWith(':')) {
      try {
        out[p[i].slice(1)] = decodeURIComponent(s[i])
      } catch {
        return null // « %E0 » mal formé : page introuvable plutôt qu'appli blanche
      }
    } else if (p[i] !== s[i]) return null
  }
  return out
}

window.addEventListener('popstate', sync)
document.addEventListener('click', (e) => {
  const a = (e.target as Element).closest?.('a')
  if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
  if (a.target || a.hasAttribute('download') || a.origin !== location.origin || a.pathname.startsWith('/api/')) return
  e.preventDefault()
  navigate(a.pathname + a.search)
})
