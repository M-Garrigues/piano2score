<script lang="ts">
  // /connexion?t=… : jamais d'envoi automatique (les scanners de mails préchargent les liens, comme flair).
  import { api, errorMessage } from '../lib/api'
  import { navigate, route } from '../lib/router.svelte'
  import { loadMe } from '../lib/session.svelte'

  const t = route.query.get('t') ?? ''
  let busy = $state(false)
  let error = $state(t ? '' : 'Ce lien est incomplet. Redemande un lien de connexion.')

  async function login() {
    busy = true
    error = ''
    try {
      await api('POST', '/auth', { t })
      await loadMe()
      navigate('/', true)
    } catch (e) {
      error = errorMessage(e)
    } finally {
      busy = false
    }
  }
</script>

<div class="narrow stack">
  <h1>Connexion</h1>
  {#if t}
    <p>Un clic et tu es dedans.</p>
    <button class="primary" onclick={login} disabled={busy}>{busy ? 'Connexion…' : 'Me connecter'}</button>
  {/if}
  {#if error}
    <p class="error" role="alert">{error}</p>
    <p><a href="/">Redemander un lien</a></p>
  {/if}
</div>
