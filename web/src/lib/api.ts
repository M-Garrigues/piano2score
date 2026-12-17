// Client de l'API (contrat : docs/api.md). Même origine : /api derrière CloudFront, proxy Vite en dev.

export type Status = 'awaiting_upload' | 'queued' | 'running' | 'done' | 'failed' | 'expired'

export interface Limits {
  max_seconds: number
  max_bytes: number
  jobs_per_day: number
  result_hours: number
}

export interface Me {
  /** open : visiteur anonyme (cookie) ; email : connexion par lien (AUTH_MODE=email). */
  mode: 'open' | 'email'
  email: string | null
  limits: Limits
  jobs_today: number
}

export interface Job {
  id: string
  status: Status
  title: string | null
  composer: string | null
  filename: string | null
  duration: number | null
  error: string | null
  created: string
  started: string | null
  finished: string | null
  expires: string
  eta_seconds?: number | null
  elapsed_seconds?: number
  files?: Partial<Record<'pdf' | 'musicxml' | 'midi' | 'preview', string>>
  warnings?: string[]
}

export interface Upload {
  url: string
  fields: Record<string, string>
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    public field?: string,
  ) {
    super(code)
  }
}

/** Appelé sur 401 (mode email, session expirée) : l'app revient à l'écran de connexion. */
export const onUnauthenticated: { fn: () => void } = { fn: () => {} }

async function sha256(text: string): Promise<string> {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')
}

export async function api<T = unknown>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {}
  let payload: string | undefined
  if (method !== 'GET') {
    payload = JSON.stringify(body ?? {})
    headers['content-type'] = 'application/json'
    // Exigé par l'OAC de CloudFront vers la Function URL (signature du corps).
    headers['x-amz-content-sha256'] = await sha256(payload)
  }
  let res: Response
  try {
    res = await fetch(`/api${path}`, { method, headers, body: payload, credentials: 'same-origin' })
  } catch {
    throw new ApiError(0, 'network')
  }
  if (res.status === 204) return undefined as T
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const err = new ApiError(res.status, data.error ?? 'internal', data.field)
    if (res.status === 401 && !path.startsWith('/auth') && !path.startsWith('/login')) onUnauthenticated.fn()
    throw err
  }
  return data as T
}

/** Dépôt direct sur S3 (POST présigné) avec progression ; XHR car fetch ne suit pas l'envoi. */
export function uploadFile(up: Upload, file: File, onProgress: (ratio: number) => void): Promise<void> {
  return new Promise((resolve, reject) => {
    const form = new FormData()
    for (const [k, v] of Object.entries(up.fields)) form.append(k, v)
    form.append('file', file) // toujours en dernier (exigence S3)
    const xhr = new XMLHttpRequest()
    xhr.open('POST', up.url)
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total)
    xhr.onload = () => (xhr.status < 300 ? resolve() : reject(new ApiError(xhr.status, 'upload_failed')))
    xhr.onerror = () => reject(new ApiError(0, 'network'))
    xhr.send(form)
  })
}

const MESSAGES: Record<string, string> = {
  network: 'Pas de réseau. Vérifie ta connexion et réessaie.',
  internal: 'Quelque chose a cassé de notre côté. Réessaie dans un instant.',
  unauthenticated: 'Ta session a expiré : reconnecte-toi.',
  bad_origin: 'Requête refusée. Recharge la page.',
  bot_check_failed: 'La vérification anti-robot a échoué. Refais-la puis réessaie.',
  not_found: 'Introuvable. Le lien est peut-être faux ou périmé.',
  rate_limited: 'Trop de tentatives. Patiente un peu avant de réessayer.',
  quota_exceeded: 'Tu as atteint ton nombre de partitions pour aujourd’hui. Reviens demain.',
  ip_quota_exceeded: 'Trop de partitions ont déjà été créées depuis ce réseau aujourd’hui. Reviens demain.',
  service_busy: 'Le service a atteint son plafond de partitions pour aujourd’hui, tous visiteurs confondus. Reviens demain.',
  too_large: 'Fichier trop lourd.',
  too_long: 'Enregistrement trop long.',
  upload_missing: 'Le fichier n’est pas arrivé. Recommence l’envoi.',
  upload_failed: 'L’envoi du fichier a échoué. Réessaie.',
  job_running: 'Calcul en cours : attends la fin pour supprimer.',
}

const FIELDS: Record<string, string> = {
  email: 'Cette adresse email ne semble pas valide.',
  filename: 'Format non pris en charge (audio ou vidéo : mp3, wav, flac, ogg, m4a, mp4, mov, webm…).',
  title: 'Titre trop long (120 caractères au plus).',
  composer: 'Compositeur trop long (120 caractères au plus).',
  t: 'Ce lien n’est plus valable (15 minutes, une seule fois). Redemande un lien.',
}

/** Message à montrer pour une erreur d'API. */
export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.code === 'invalid_input' && e.field && FIELDS[e.field]) return FIELDS[e.field]
    if (e.code === 'invalid_input') return 'Saisie invalide.'
    return MESSAGES[e.code] ?? MESSAGES.internal
  }
  return MESSAGES.internal
}
