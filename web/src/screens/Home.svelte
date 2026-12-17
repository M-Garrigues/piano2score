<script lang="ts">
  // Accueil : dépôt d'un enregistrement (titre et compositeur facultatifs) et liste de mes partitions récentes.
  import { api, errorMessage, uploadFile, type Job, type Upload } from '../lib/api'
  import { checkFile, dateTime, duration, isActive, STATUS } from '../lib/format'
  import { navigate } from '../lib/router.svelte'
  import { session } from '../lib/session.svelte'
  import Turnstile from '../lib/Turnstile.svelte'

  const me = $derived(session.me!)
  let file = $state<File | null>(null)
  let seconds = $state<number | null>(null)
  let title = $state('')
  let composer = $state('')
  let busy = $state(false)
  let sent = $state(0) // part envoyée (0-1)
  let error = $state('')
  let jobs = $state<Job[]>([])
  let token = $state('') // Turnstile : exigé à chaque création
  let turnstile: Turnstile | undefined = $state()

  const problem = $derived(file ? checkFile(file.name, file.size, seconds, me.limits) : null)
  const left = $derived(Math.max(0, me.limits.jobs_per_day - me.jobs_today))

  /** Durée lue par le navigateur (null si le format ne le permet pas : le serveur vérifiera). */
  function probe(f: File): Promise<number | null> {
    return new Promise((resolve) => {
      const url = URL.createObjectURL(f)
      const el = document.createElement(f.type.startsWith('video') ? 'video' : 'audio')
      const done = (v: number | null) => {
        URL.revokeObjectURL(url)
        resolve(v)
      }
      el.preload = 'metadata'
      el.onloadedmetadata = () => done(Number.isFinite(el.duration) ? el.duration : null)
      el.onerror = () => done(null)
      setTimeout(() => done(null), 5000)
      el.src = url
    })
  }

  let over = $state(false)
  let input: HTMLInputElement

  async function pick(e: Event) {
    await take((e.currentTarget as HTMLInputElement).files?.[0] ?? null)
  }

  async function drop(e: DragEvent) {
    e.preventDefault()
    over = false
    if (busy) return
    const f = e.dataTransfer?.files?.[0] ?? null
    if (f && input) {
      const dt = new DataTransfer()
      dt.items.add(f)
      input.files = dt.files
    }
    await take(f)
  }

  async function take(f: File | null) {
    file = f
    seconds = null
    error = ''
    if (f) seconds = await probe(f)
  }

  async function submit(e: SubmitEvent) {
    e.preventDefault()
    if (!file || problem || !token) return
    busy = true
    error = ''
    sent = 0
    try {
      const { job, upload } = await api<{ job: Job; upload: Upload }>('POST', '/jobs', {
        filename: file.name,
        size: file.size,
        duration: seconds,
        title: title.trim() || null,
        composer: composer.trim() || null,
        turnstile: token,
      })
      me.jobs_today += 1
      await uploadFile(upload, file, (r) => (sent = r))
      await api('POST', `/jobs/${job.id}/start`, {})
      navigate(`/p/${job.id}`)
    } catch (err) {
      error = errorMessage(err)
      turnstile?.reset() // jeton à usage unique
    } finally {
      busy = false
    }
  }

  async function refresh() {
    jobs = (await api<{ jobs: Job[] }>('GET', '/jobs')).jobs
  }

  $effect(() => {
    refresh().catch(() => {})
    const t = setInterval(() => {
      if (jobs.some((j) => isActive(j.status))) refresh().catch(() => {})
    }, 5000)
    return () => clearInterval(t)
  })
</script>

<div class="narrow stack">
  <h1>Nouvelle partition</h1>
  <p>
    Envoie un enregistrement de piano solo : quelques minutes plus tard, tu récupères la partition en PDF, en
    MusicXML et en MIDI.{me.mode === 'open' ? ' Sans compte ni email.' : ''}
  </p>
  <p class="muted">
    Piano solo, audio ou vidéo, {duration(me.limits.max_seconds)} au plus. Le calcul prend à peu près la durée de
    l’enregistrement. Tes fichiers sont supprimés au bout de {me.limits.result_hours} h.
  </p>

  <form class="card stack" onsubmit={submit}>
    <div>
      <span class="label" id="file-label">Enregistrement</span>
      <label
        class="drop"
        class:over
        class:chosen={!!file}
        class:disabled={busy}
        ondragover={(e) => {
          e.preventDefault()
          over = !busy
        }}
        ondragleave={() => (over = false)}
        ondrop={drop}
      >
        <input
          bind:this={input}
          id="file"
          class="visually-hidden"
          type="file"
          accept="audio/*,video/*"
          onchange={pick}
          disabled={busy}
          required
          aria-labelledby="file-label"
        />
        <svg aria-hidden="true" viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor"
          stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 18V5l11-2v13" /><circle cx="6" cy="18" r="3" /><circle cx="17" cy="16" r="3" />
        </svg>
        {#if file}
          <span class="name">{file.name}</span>
          <span class="muted small">
            {seconds !== null && !problem ? duration(seconds) + ' · ' : ''}{(file.size / 1e6).toFixed(1).replace('.', ',')} Mo · changer de fichier
          </span>
        {:else}
          <span class="name">Choisir un fichier ou le déposer ici</span>
          <span class="muted small">MP3, WAV, M4A, FLAC, MP4…</span>
        {/if}
      </label>
    </div>
    <div>
      <label for="title">Titre <span class="muted">(facultatif)</span></label>
      <input id="title" type="text" maxlength="120" bind:value={title} disabled={busy} placeholder="Prélude op. 28 n° 4" />
    </div>
    <div>
      <label for="composer">Compositeur <span class="muted">(facultatif)</span></label>
      <input id="composer" type="text" maxlength="120" bind:value={composer} disabled={busy} placeholder="Frédéric Chopin" />
    </div>
    <Turnstile bind:this={turnstile} bind:token bind:error />
    {#if problem}<p class="error" role="alert">{problem}</p>{/if}
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    {#if busy}
      <progress max="1" value={sent} aria-label="Envoi du fichier"></progress>
    {/if}
    <button class="primary" disabled={busy || !file || !!problem || !token || left === 0}>
      {busy ? 'Envoi…' : 'Créer la partition'}
    </button>
    <p class="muted small">
      {left === 0 ? 'Plus de partition possible aujourd’hui : reviens demain.' : `Encore ${left} aujourd’hui.`}
    </p>
  </form>

  {#if jobs.length}
    <h2>Mes partitions</h2>
    <ul class="jobs">
      {#each jobs as j (j.id)}
        <li class="card spread">
          <a href={`/p/${j.id}`}>{j.title || j.filename || 'Sans titre'}</a>
          <span class="small muted">{STATUS[j.status]} · {dateTime(j.created)}</span>
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .jobs {
    list-style: none;
    padding: 0;
    display: grid;
    gap: 8px;
  }
  .label {
    display: block;
    font-weight: 500;
    margin-bottom: 6px;
  }
  .drop {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    margin: 0;
    padding: 22px 16px;
    text-align: center;
    font-weight: 400;
    color: var(--muted);
    background: var(--paper);
    border: 1.5px dashed var(--line);
    border-radius: var(--radius);
    cursor: pointer;
    transition: border-color 0.15s, background 0.15s;
  }
  .drop:hover,
  .drop.over {
    border-color: var(--accent);
    color: var(--ink);
  }
  .drop.over {
    background: var(--card);
  }
  .drop.chosen {
    border-style: solid;
    color: var(--ink);
  }
  .drop.disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
  .drop:focus-within {
    outline: 3px solid var(--focus);
    outline-offset: 2px;
  }
  .name {
    font-weight: 600;
    color: var(--ink);
    word-break: break-word;
  }
  .visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
  }
  progress {
    width: 100%;
    height: 8px;
    appearance: none;
    border: 0;
    border-radius: 4px;
    background: var(--line);
    overflow: hidden;
  }
  progress::-webkit-progress-bar {
    background: var(--line);
  }
  progress::-webkit-progress-value {
    background: var(--accent);
  }
  progress::-moz-progress-bar {
    background: var(--accent);
  }
</style>
