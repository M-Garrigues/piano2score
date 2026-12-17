<script lang="ts">
  // /p/:id : avancement (estimé d'après la durée audio), puis téléchargements et aperçu de la 1re page.
  import { api, ApiError, errorMessage, type Job } from '../lib/api'
  import { dateTime, duration, isActive, JOB_ERRORS, progress, STATUS } from '../lib/format'
  import { navigate } from '../lib/router.svelte'

  let { id }: { id: string } = $props()
  let job = $state<Job | null>(null)
  let error = $state('')

  async function load() {
    try {
      job = await api<Job>('GET', `/jobs/${id}`)
      error = ''
    } catch (e) {
      error = errorMessage(e)
      if (e instanceof ApiError && e.status === 404) job = null
    }
  }

  $effect(() => {
    load()
    const t = setInterval(() => job && isActive(job.status) && load(), 4000)
    return () => clearInterval(t)
  })

  async function remove() {
    if (!confirm('Supprimer cette partition et ses fichiers ?')) return
    try {
      await api('DELETE', `/jobs/${id}`, {})
      navigate('/')
    } catch (e) {
      error = errorMessage(e)
    }
  }

  const ratio = $derived(job ? progress(job) : null)
</script>

<div class="narrow stack">
  {#if job}
    <h1>{job.title || job.filename || 'Sans titre'}</h1>
    {#if job.composer}<p class="muted">{job.composer}</p>{/if}
    <p>
      <span class="tag">{STATUS[job.status]}</span>
      {#if job.duration}<span class="muted small">enregistrement de {duration(job.duration)}</span>{/if}
    </p>

    {#if isActive(job.status)}
      <div class="card stack" aria-live="polite">
        {#if job.status === 'queued'}
          <p>En attente d’un calculateur libre…</p>
          <progress aria-label="En attente"></progress>
        {:else if job.status === 'running'}
          <p>
            Transcription, partition, gravure…
            {#if job.eta_seconds}<span class="muted">environ {duration(job.eta_seconds)} au total.</span>{/if}
          </p>
          {#if ratio !== null}<progress max="1" value={ratio} aria-label="Avancement estimé"></progress>{:else}<progress
            ></progress>{/if}
        {:else}
          <p>Le fichier n’est pas encore arrivé.</p>
        {/if}
        <p class="muted small">Tu peux fermer cette page : la partition t’attendra ici.</p>
      </div>
    {:else if job.status === 'done' && job.files}
      <div class="row">
        {#if job.files.pdf}<a class="btn primary" href={job.files.pdf}>Télécharger le PDF</a>{/if}
        {#if job.files.musicxml}<a class="btn" href={job.files.musicxml}>MusicXML</a>{/if}
        {#if job.files.midi}<a class="btn" href={job.files.midi}>MIDI</a>{/if}
      </div>
      {#if job.warnings?.includes('fallback')}
        <p class="notice">Partition de secours (moteur simplifié) : le rythme est approximatif.</p>
      {:else if job.warnings?.includes('review')}
        <p class="muted small">Certains passages sont incertains (mesure, rythme) : relis avant de jouer.</p>
      {/if}
      {#if job.files.preview}
        <img class="preview card" src={job.files.preview} alt="Aperçu de la première page de la partition" />
      {/if}
      <p class="muted small">Fichiers disponibles jusqu’au {dateTime(job.expires)}, puis supprimés.</p>
    {:else if job.status === 'failed'}
      <p class="error">{JOB_ERRORS[job.error ?? 'internal'] ?? JOB_ERRORS.internal}</p>
    {:else}
      <p class="muted">Les fichiers de cette partition ont été supprimés.</p>
    {/if}

    {#if !isActive(job.status) || job.status === 'awaiting_upload'}
      <p><button class="link danger" onclick={remove}>Supprimer</button></p>
    {/if}
  {:else if !error}
    <p class="muted">Chargement…</p>
  {/if}
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <p><a href="/">← Mes partitions</a></p>
</div>

<style>
  .preview {
    width: 100%;
    height: auto;
    padding: 0;
    background: #fff;
  }
  progress {
    width: 100%;
  }
</style>
