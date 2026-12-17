<script lang="ts">
  // Mode e-mail (AUTH_MODE=email) seulement : lien magique (comme flair), email + Turnstile → « Regarde tes mails ».
  import { api, errorMessage } from '../lib/api'
  import Turnstile from '../lib/Turnstile.svelte'
  import { t } from '../lib/i18n.svelte'

  const RESEND_DELAY = 60

  let email = $state('')
  let token = $state('')
  let busy = $state(false)
  let error = $state('')
  let sent = $state(false)
  let wait = $state(0)
  let turnstile: Turnstile | undefined = $state()

  $effect(() => {
    if (wait <= 0) return
    const t = setTimeout(() => (wait -= 1), 1000)
    return () => clearTimeout(t)
  })

  async function submit(e: SubmitEvent) {
    e.preventDefault()
    if (!token) return
    busy = true
    error = ''
    try {
      await api('POST', '/login', { email: email.trim(), turnstile: token })
      sent = true
      wait = RESEND_DELAY
    } catch (err) {
      error = errorMessage(err)
      turnstile?.reset()
    } finally {
      busy = false
    }
  }
</script>

<div class="narrow stack">
  {#if sent}
    <h1>{t().login.checkMail}</h1>
    <p>
      {t().login.sentIf} <strong>{email.trim()}</strong> {t().login.sentRest} {t().login.validity}
    </p>
    <p class="muted">{t().login.spam}</p>
    {#if wait > 0}
      <p class="muted small" aria-live="polite">{t().login.wait(wait)}</p>
    {:else}
      <button type="button" onclick={() => (sent = false)}>{t().login.resend}</button>
    {/if}
  {:else}
    <h1>{t().login.title}</h1>
    <p>{t().login.intro}</p>
    <p class="muted">{t().login.private}</p>

    <form class="card stack" onsubmit={submit}>
      <div>
        <label for="email">{t().login.email}</label>
        <input
          id="email"
          type="email"
          autocomplete="email"
          required
          bind:value={email}
          aria-describedby="email-hint"
          aria-invalid={error ? true : undefined}
        />
        <p id="email-hint" class="muted small">{t().login.hint}</p>
      </div>
      <Turnstile bind:this={turnstile} bind:token bind:error />
      {#if error}<p class="error" role="alert">{error}</p>{/if}
      <button class="primary" disabled={busy || !token}>{busy ? t().login.sending : t().login.submit}</button>
    </form>
  {/if}
</div>
