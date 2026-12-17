<script lang="ts">
  // Mode e-mail (AUTH_MODE=email) seulement : lien magique (comme flair), email + Turnstile → « Regarde tes mails ».
  import { api, errorMessage } from '../lib/api'
  import Turnstile from '../lib/Turnstile.svelte'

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
    <h1>Regarde tes mails</h1>
    <p>
      Si <strong>{email.trim()}</strong> fait partie des adresses invitées, un lien de connexion vient de partir. Il est
      valable <strong>15 minutes</strong>, et une seule fois.
    </p>
    <p class="muted">Rien dans la boîte de réception ? Regarde les spams, ou demande une invitation.</p>
    {#if wait > 0}
      <p class="muted small" aria-live="polite">Tu pourras redemander un lien dans {wait} s.</p>
    {:else}
      <button type="button" onclick={() => (sent = false)}>Renvoyer un lien</button>
    {/if}
  {:else}
    <h1>Du piano à la partition</h1>
    <p>
      Envoie un enregistrement de piano solo (audio ou vidéo, 10 minutes au plus) : tu récupères quelques minutes plus
      tard une partition en PDF, en MusicXML et en MIDI.
    </p>
    <p class="muted">Service privé, sur invitation, pour un usage personnel et non commercial.</p>

    <form class="card stack" onsubmit={submit}>
      <div>
        <label for="email">Ton email</label>
        <input
          id="email"
          type="email"
          autocomplete="email"
          required
          bind:value={email}
          aria-describedby="email-hint"
          aria-invalid={error ? true : undefined}
        />
        <p id="email-hint" class="muted small">Pas de mot de passe : on t'envoie un lien pour te connecter.</p>
      </div>
      <Turnstile bind:this={turnstile} bind:token bind:error />
      {#if error}<p class="error" role="alert">{error}</p>{/if}
      <button class="primary" disabled={busy || !token}>{busy ? 'Envoi…' : 'Recevoir mon lien'}</button>
    </form>
  {/if}
</div>
