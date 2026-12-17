// Formats et règles d'affichage, sans dépendance au DOM (testés par format.test.ts).
import type { Job, Limits } from './api'

export const EXTENSIONS = ['mp3', 'wav', 'flac', 'ogg', 'oga', 'opus', 'm4a', 'aac', 'mp4', 'm4v', 'mov', 'webm', 'mkv']

/** 95.4 → « 1 min 35 s », 600 → « 10 min ». */
export function duration(s: number): string {
  const t = Math.round(s)
  const m = Math.floor(t / 60)
  const r = t % 60
  if (!m) return `${r} s`
  return r ? `${m} min ${r} s` : `${m} min`
}

export function megabytes(bytes: number): string {
  return `${Math.round(bytes / 2 ** 20)} Mo`
}

/** Erreur à afficher avant l'envoi, ou null si le fichier est acceptable. */
export function checkFile(name: string, size: number, seconds: number | null, lim: Limits): string | null {
  const ext = name.includes('.') ? name.split('.').pop()!.toLowerCase() : ''
  if (!EXTENSIONS.includes(ext)) return 'Format non pris en charge : envoie un fichier audio ou vidéo (mp3, wav, m4a, mp4…).'
  if (size > lim.max_bytes) return `Fichier trop lourd (${megabytes(size)}, maximum ${megabytes(lim.max_bytes)}).`
  if (seconds !== null && seconds > lim.max_seconds + 1)
    return `Enregistrement trop long (${duration(seconds)}, maximum ${duration(lim.max_seconds)}). Coupe-le en plusieurs morceaux.`
  return null
}

/** Avancement estimé d'un calcul (0-0,97 : on n'affiche jamais 100 % avant la fin réelle). */
export function progress(job: Pick<Job, 'status' | 'eta_seconds' | 'elapsed_seconds'>): number | null {
  if (job.status === 'done') return 1
  if (job.status !== 'running' || !job.eta_seconds) return null
  return Math.min(0.97, (job.elapsed_seconds ?? 0) / job.eta_seconds)
}

export const STATUS: Record<Job['status'], string> = {
  awaiting_upload: 'Envoi en cours',
  queued: 'En file d’attente',
  running: 'Calcul en cours',
  done: 'Prête',
  failed: 'Échec',
  expired: 'Expirée',
}

export const JOB_ERRORS: Record<string, string> = {
  too_long: 'Enregistrement trop long.',
  unreadable: 'Fichier illisible ou sans piste audio.',
  timeout: 'Le calcul a pris trop de temps. Essaie un extrait plus court.',
  internal: 'Le calcul a échoué. Réessaie, ou essaie un autre enregistrement.',
  upload_missing: 'Le fichier n’est jamais arrivé.',
  expired: 'La file d’attente était trop longue. Relance plus tard.',
}

export function isActive(status: Job['status']): boolean {
  return status === 'awaiting_upload' || status === 'queued' || status === 'running'
}

export function dateTime(iso: string): string {
  return new Date(iso).toLocaleString('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })
}
