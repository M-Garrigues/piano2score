# API piano2score

Base : `/api` (même origine que le site, derrière CloudFront). JSON UTF-8, `Cache-Control: no-store`.
Requêtes autres que GET : `Content-Type: application/json`, `Origin: https://piano2score.optrail.eu`,
`x-amz-content-sha256: <sha256 hex du corps>` (signature OAC de CloudFront vers la Function URL).
Authentification : cookie `__Host-p2s` (30 jours). Sauf mention « public », une route exige une session
d'une adresse **toujours** présente dans `ALLOWED_EMAILS` (sinon `unauthenticated` 401).

## Erreurs

`{"error": "<code>"}` (et `"field"` pour `invalid_input`) :

| Code | HTTP | Sens |
|---|---|---|
| `unauthenticated` | 401 | pas de session valide |
| `bad_origin` | 403 | Origin ou Content-Type refusé |
| `bot_check_failed` | 403 | Turnstile refusé |
| `not_found` | 404 | tâche inconnue (ou d'un autre utilisateur) |
| `upload_missing` | 409 | `start` avant la fin du dépôt S3 |
| `job_running` | 409 | suppression d'une tâche en cours |
| `invalid_input` | 422 | champ invalide |
| `too_large` | 422 | fichier > `max_bytes` (300 Mo) |
| `too_long` | 422 | durée annoncée > `max_seconds` (600 s) |
| `rate_limited` | 429 | trop de demandes de lien (3/h par adresse, 10/h par IP) |
| `quota_exceeded` | 429 | tâches du jour épuisées (`jobs_per_day`, 5) |
| `service_busy` | 429 | plafond global du jour atteint (`JOBS_PER_DAY_ALL`, 40) |

## Session

- `POST /api/login` — public. `{"email", "turnstile"}` → **204**, toujours, que l'adresse soit autorisée
  ou non (on ne révèle pas la liste). Mail envoyé aux seules adresses autorisées (lien 15 min, usage unique).
- `POST /api/auth` — public. `{"t"}` → **200** `{"email"}`, pose le cookie.
- `POST /api/logout` — public. → **204**, efface le cookie.
- `GET /api/me` → `{"email", "limits": {"max_seconds", "max_bytes", "jobs_per_day", "result_hours"}, "jobs_today"}`.

## Tâches

`Job` : `{"id", "status", "title", "composer", "filename", "duration", "error", "created", "started",
"finished", "expires"}` ; `running` ajoute `eta_seconds` (≈ durée audio × 1,0 + 30 s) et `elapsed_seconds` ;
`done` ajoute `files` (`pdf`, `musicxml`, `midi`, `preview` : URL S3 présignées, 1 h) et `warnings`
(`fallback` : repli music21 ; `review` : passages incertains).

`status` : `awaiting_upload` → `queued` → `running` → `done` | `failed` ; `expired` après `expires`
(48 h). `error` (si `failed`) : `too_long`, `unreadable`, `timeout`, `internal`, `upload_missing`, `expired`.

1. `POST /api/jobs` `{"filename", "size", "duration"?, "title"?, "composer"?}` → **201**
   `{"job": Job, "upload": {"url", "fields"}}`. Compte dans le quota du jour. Extensions : mp3, wav, flac,
   ogg, oga, opus, m4a, aac, mp4, m4v, mov, webm, mkv. `duration` (lue par le navigateur) permet un refus
   immédiat ; le worker la revérifie (ffprobe).
2. Le navigateur dépose le fichier : `POST upload.url` en `multipart/form-data` (`fields` puis `file`),
   valable 15 min, taille bornée par S3.
3. `POST /api/jobs/{id}/start` `{}` → **200** `Job` (`queued`) ; idempotent. Invoque le worker en asynchrone.
4. `GET /api/jobs/{id}` → `Job` (sondage toutes les 4 s côté front). `GET /api/jobs` → `{"jobs": Job[]}` (20 dernières).
5. `DELETE /api/jobs/{id}` `{}` → **204** : supprime tout de suite le dépôt, les résultats et la tâche.
