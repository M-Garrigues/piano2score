<script lang="ts">
  // /p/:id : avancement (estimé d'après la durée audio), puis téléchargements et aperçu de la 1re page.
  import { api, ApiError, errorMessage, type Job } from '../lib/api'
  import { dateTime, duration, isActive, jobError, progress } from '../lib/format'
  import { t } from '../lib/i18n.svelte'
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
    if (!confirm(t().job.confirmDelete)) return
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
    <h1>{job.title || job.filename || t().home.untitled}</h1>
    {#if job.composer}<p class="muted">{job.composer}</p>{/if}
    <p>
      <span class="tag">{t().status[job.status]}</span>
      {#if job.duration}<span class="muted small">{t().job.recordingOf(duration(job.duration))}</span>{/if}
    </p>

    {#if isActive(job.status)}
      <div class="card stack" aria-live="polite">
        {#if job.status === 'queued'}
          <p>{t().job.waiting}</p>
          <progress aria-label={t().job.waitingLabel}></progress>
        {:else if job.status === 'running'}
          <p>
            {t().job.running}
            {#if job.eta_seconds}<span class="muted">{t().job.eta(duration(job.eta_seconds))}</span>{/if}
          </p>
          {#if ratio !== null}<progress max="1" value={ratio} aria-label={t().job.progress}></progress>{:else}<progress
            ></progress>{/if}
        {:else}
          <p>{t().job.notArrived}</p>
        {/if}
        <p class="muted small">{t().job.canClose}</p>
      </div>
    {:else if job.status === 'done' && job.files}
      <div class="row">
        {#if job.files.pdf}<a class="btn primary" href={job.files.pdf}>{t().job.pdf}</a>{/if}
        {#if job.files.musicxml}<a class="btn" href={job.files.musicxml}>MusicXML</a>{/if}
        {#if job.files.midi}<a class="btn" href={job.files.midi}>MIDI</a>{/if}
      </div>
      {#if job.warnings?.includes('fallback')}
        <p class="notice">{t().job.fallback}</p>
      {:else if job.warnings?.includes('review')}
        <p class="muted small">{t().job.review}</p>
      {/if}
      {#if job.files.preview}
        <img class="preview card" src={job.files.preview} alt={t().job.previewAlt} />
      {/if}
      <p class="muted small">{t().job.until(dateTime(job.expires))}</p>
    {:else if job.status === 'failed'}
      <p class="error">{jobError(job.error)}</p>
    {:else}
      <p class="muted">{t().job.gone}</p>
    {/if}

    {#if !isActive(job.status) || job.status === 'awaiting_upload'}
      <p><button class="link danger" onclick={remove}>{t().job.delete}</button></p>
    {/if}
  {:else if !error}
    <p class="muted">{t().app.loading}</p>
  {/if}
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <p><a href="/">{t().job.back}</a></p>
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
