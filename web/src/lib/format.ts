// Formats et règles d'affichage, sans dépendance au DOM (testés par format.test.ts).
import type { Job, Limits } from './api'
import { DICTS, i18n, LOCALES, type Lang } from './i18n.svelte'

export const EXTENSIONS = ['mp3', 'wav', 'flac', 'ogg', 'oga', 'opus', 'm4a', 'aac', 'mp4', 'm4v', 'mov', 'webm', 'mkv']

/** 95.4 → « 1 min 35 s », 600 → « 10 min » (même notation en anglais). */
export function duration(s: number): string {
  const t = Math.round(s)
  const m = Math.floor(t / 60)
  const r = t % 60
  if (!m) return `${r} s`
  return r ? `${m} min ${r} s` : `${m} min`
}

/** Taille en Mio : « 5,2 Mo » / « 5.2 MB » (digits décimales). */
export function megabytes(bytes: number, digits = 0, lang: Lang = i18n.lang): string {
  const n = new Intl.NumberFormat(LOCALES[lang], { minimumFractionDigits: digits, maximumFractionDigits: digits })
  return `${n.format(bytes / 2 ** 20)} ${DICTS[lang].units.mb}`
}

/** Erreur à afficher avant l'envoi, ou null si le fichier est acceptable. */
export function checkFile(
  name: string,
  size: number,
  seconds: number | null,
  lim: Limits,
  lang: Lang = i18n.lang,
): string | null {
  const d = DICTS[lang].file
  const ext = name.includes('.') ? name.split('.').pop()!.toLowerCase() : ''
  if (!EXTENSIONS.includes(ext)) return d.badFormat
  if (size > lim.max_bytes) return d.tooBig(megabytes(size, 0, lang), megabytes(lim.max_bytes, 0, lang))
  if (seconds !== null && seconds > lim.max_seconds + 1)
    return d.tooLong(duration(seconds), duration(lim.max_seconds))
  return null
}

/** Avancement estimé d'un calcul (0-0,97 : on n'affiche jamais 100 % avant la fin réelle). */
export function progress(job: Pick<Job, 'status' | 'eta_seconds' | 'elapsed_seconds'>): number | null {
  if (job.status === 'done') return 1
  if (job.status !== 'running' || !job.eta_seconds) return null
  return Math.min(0.97, (job.elapsed_seconds ?? 0) / job.eta_seconds)
}

/** Message d'échec d'une tâche (code inconnu → message générique). */
export function jobError(code: string | null, lang: Lang = i18n.lang): string {
  const e = DICTS[lang].jobErrors as Record<string, string>
  return e[code ?? 'internal'] ?? e.internal
}

export function isActive(status: Job['status']): boolean {
  return status === 'awaiting_upload' || status === 'queued' || status === 'running'
}

export function dateTime(iso: string, lang: Lang = i18n.lang): string {
  return new Intl.DateTimeFormat(LOCALES[lang], { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso))
}
