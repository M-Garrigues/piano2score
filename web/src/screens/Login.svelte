<script lang="ts">
  // Connexion par lien magique (comme flair) : email + Turnstile → « Regarde tes mails ».
  import { api, errorMessage } from '../lib/api'

  type Turnstile = {
    render: (el: HTMLElement, opts: Record<string, unknown>) => string
    reset: (id: string) => void
    remove: (id: string) => void
  }
  const SITEKEY = import.meta.env.VITE_TURNSTILE_SITEKEY as string | undefined
  const RESEND_DELAY = 60

  let email = $state('')
  let token = $state(SITEKEY ? '' : 'dev') // sans clé (dev local) : pas de widget, le serveur de dev accepte tout
  let busy = $state(false)
  let error = $state('')
  let sent = $state(false)
  let wait = $state(0)
  let box: HTMLDivElement | undefined = $state()
  let widget = ''

  let script: Promise<Turnstile> | undefined
  function loadTurnstile(): Promise<Turnstile> {
    script ??= new Promise((resolve, reject) => {
      const s = document.createElement('script')
      s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'
      s.async = true
      s.onload = () => resolve((window as unknown as { turnstile: Turnstile }).turnstile)
      s.onerror = () => {
        script = undefined
        reject(new Error('turnstile'))
      }
      document.head.append(s)
    })
    return script
  }

  $effect(() => {
    if (!SITEKEY || !box) return
    const el = box
    let ts: Turnstile | undefined
    loadTurnstile()
      .then((t) => {
        ts = t
        widget = t.render(el, {
          sitekey: SITEKEY,
          language: 'fr',
          callback: (v: string) => (token = v),
          'expired-callback': () => (token = ''),
          'error-callback': () => (token = ''),
        })
      })
      .catch(() => (error = 'La vérification anti-robot ne se charge pas. Vérifie ta connexion puis recharge la page.'))
    return () => {
      if (ts && widget) ts.remove(widget)
      widget = ''
      token = ''
    }
  })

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
      if (SITEKEY && widget) {
        token = ''
        loadTurnstile().then((t) => t.reset(widget))
      }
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
      {#if SITEKEY}<div bind:this={box}></div>{/if}
      {#if error}<p class="error" role="alert">{error}</p>{/if}
      <button class="primary" disabled={busy || !token}>{busy ? 'Envoi…' : 'Recevoir mon lien'}</button>
    </form>
  {/if}
</div>
