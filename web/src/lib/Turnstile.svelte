<script lang="ts">
  // Vérification anti-robot Cloudflare Turnstile. Sans clé de site (dev local) : pas de widget, jeton « dev »
  // (accepté par le seul serveur de dev). Un jeton ne sert qu'une fois : appeler reset() après chaque envoi.
  type TS = {
    render: (el: HTMLElement, opts: Record<string, unknown>) => string
    reset: (id: string) => void
    remove: (id: string) => void
  }
  const SITEKEY = import.meta.env.VITE_TURNSTILE_SITEKEY as string | undefined

  let { token = $bindable(''), error = $bindable('') }: { token?: string; error?: string } = $props()
  if (!SITEKEY) token = 'dev'

  let box: HTMLDivElement | undefined = $state()
  let widget = ''
  let script: Promise<TS> | undefined

  function load(): Promise<TS> {
    script ??= new Promise((resolve, reject) => {
      const s = document.createElement('script')
      s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'
      s.async = true
      s.onload = () => resolve((window as unknown as { turnstile: TS }).turnstile)
      s.onerror = () => {
        script = undefined
        reject(new Error('turnstile'))
      }
      document.head.append(s)
    })
    return script
  }

  export function reset() {
    if (!SITEKEY || !widget) return
    token = ''
    load().then((t) => t.reset(widget))
  }

  $effect(() => {
    if (!SITEKEY || !box) return
    const el = box
    let ts: TS | undefined
    load()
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
</script>

{#if SITEKEY}<div bind:this={box}></div>{/if}
