<script lang="ts">
  // Accueil : dépôt d'un enregistrement (titre et compositeur facultatifs) et liste de mes partitions récentes.
  import { api, errorMessage, uploadFile, type Job, type Upload } from '../lib/api'
  import { checkFile, dateTime, duration, isActive, STATUS } from '../lib/format'
  import { navigate } from '../lib/router.svelte'
  import { session } from '../lib/session.svelte'

  const me = $derived(session.me!)
  let file = $state<File | null>(null)
  let seconds = $state<number | null>(null)
  let title = $state('')
  let composer = $state('')
  let busy = $state(false)
  let sent = $state(0) // part envoyée (0-1)
  let error = $state('')
  let jobs = $state<Job[]>([])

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

  async function pick(e: Event) {
    const f = (e.currentTarget as HTMLInputElement).files?.[0] ?? null
    file = f
    seconds = null
    error = ''
    if (f) seconds = await probe(f)
  }

  async function submit(e: SubmitEvent) {
    e.preventDefault()
    if (!file || problem) return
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
      })
      me.jobs_today += 1
      await uploadFile(upload, file, (r) => (sent = r))
      await api('POST', `/jobs/${job.id}/start`, {})
      navigate(`/p/${job.id}`)
    } catch (err) {
      error = errorMessage(err)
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
  <p class="muted">
    Piano solo, audio ou vidéo, {duration(me.limits.max_seconds)} au plus. Le calcul prend à peu près la durée de
    l’enregistrement. Tes fichiers sont supprimés au bout de {me.limits.result_hours} h.
  </p>

  <form class="card stack" onsubmit={submit}>
    <div>
      <label for="file">Enregistrement</label>
      <input id="file" type="file" accept="audio/*,video/*" onchange={pick} disabled={busy} required />
      {#if file && seconds !== null && !problem}<p class="muted small">{duration(seconds)}</p>{/if}
    </div>
    <div>
      <label for="title">Titre <span class="muted">(facultatif)</span></label>
      <input id="title" maxlength="120" bind:value={title} disabled={busy} placeholder="Prélude op. 28 n° 4" />
    </div>
    <div>
      <label for="composer">Compositeur <span class="muted">(facultatif)</span></label>
      <input id="composer" maxlength="120" bind:value={composer} disabled={busy} placeholder="Frédéric Chopin" />
    </div>
    {#if problem}<p class="error" role="alert">{problem}</p>{/if}
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    {#if busy}
      <progress max="1" value={sent} aria-label="Envoi du fichier"></progress>
    {/if}
    <button class="primary" disabled={busy || !file || !!problem || left === 0}>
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
  progress {
    width: 100%;
  }
  input[type='file'] {
    width: 100%;
  }
</style>
