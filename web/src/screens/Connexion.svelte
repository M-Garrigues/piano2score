<script lang="ts">
  // /connexion?t=… : jamais d'envoi automatique (les scanners de mails préchargent les liens, comme flair).
  import { api, errorMessage } from '../lib/api'
  import { navigate, route } from '../lib/router.svelte'
  import { loadMe } from '../lib/session.svelte'
  import { t as tr } from '../lib/i18n.svelte'

  const t = route.query.get('t') ?? ''
  let busy = $state(false)
  let error = $state(t ? '' : tr().connect.incomplete)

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
  <h1>{tr().connect.title}</h1>
  {#if t}
    <p>{tr().connect.oneClick}</p>
    <button class="primary" onclick={login} disabled={busy}>{busy ? tr().connect.busy : tr().connect.submit}</button>
  {/if}
  {#if error}
    <p class="error" role="alert">{error}</p>
    <p><a href="/">{tr().connect.again}</a></p>
  {/if}
</div>
