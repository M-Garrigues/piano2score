<script lang="ts">
  import type { Component } from 'svelte'
  import { api } from './lib/api'
  import { match, navigate, route } from './lib/router.svelte'
  import { loadMe, session } from './lib/session.svelte'
  import Connexion from './screens/Connexion.svelte'
  import Home from './screens/Home.svelte'
  import Job from './screens/Job.svelte'
  import Legal from './screens/Legal.svelte'
  import Login from './screens/Login.svelte'
  import NotFound from './screens/NotFound.svelte'

  // [motif, écran, public ?] — un écran public s'affiche sans session. En mode open, GET /me crée
  // l'identité anonyme : session.me est toujours là et l'écran de connexion n'apparaît jamais.
  const ROUTES: [string, Component<any>, boolean][] = [
    ['/', Home, false],
    ['/connexion', Connexion, true],
    ['/mentions-legales', Legal, true],
    ['/p/:id', Job, false],
  ]

  let failed = $state(false)
  loadMe().catch(() => (failed = true))

  type Current = { screen: Component<any>; params: Record<string, string>; pub: boolean }
  const current: Current = $derived.by((): Current => {
    for (const [pattern, screen, pub] of ROUTES) {
      const params = match(pattern, route.path)
      if (params) return { screen, params, pub }
    }
    return { screen: NotFound as Component<any>, params: {}, pub: true }
  })

  async function logout() {
    await api('POST', '/logout', {}).catch(() => {})
    session.me = null
    navigate('/')
  }
</script>

<a class="skip visually-hidden" href="#main">Aller au contenu</a>
<header class="top">
  <a href="/" class="home brand" aria-label="piano2score, accueil">piano2score</a>
  {#if session.me?.email}
    <button class="link" onclick={logout}>Déconnexion</button>
  {/if}
</header>

<main id="main" class="page">
  {#if failed}
    <p class="error">Impossible de joindre piano2score. Vérifie ta connexion puis recharge la page.</p>
  {:else if !session.loaded}
    <p class="muted" aria-live="polite">Chargement…</p>
  {:else if current.pub}
    <current.screen {...current.params} />
  {:else if !session.me}
    <Login />
  {:else}
    <current.screen {...current.params} />
  {/if}
</main>

<footer class="foot small muted">
  Usage personnel et non commercial · <a href="/mentions-legales">Mentions légales et licences</a>
</footer>

<style>
  .top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    max-width: 720px;
    margin: 0 auto;
    padding: 16px;
  }
  .brand {
    font-family: var(--serif);
    font-size: 1.5rem;
    font-weight: 600;
    color: var(--ink);
    text-decoration: none;
    letter-spacing: -0.5px;
  }
  .foot {
    max-width: 720px;
    margin: 48px auto 24px;
    padding: 0 16px;
  }
</style>
