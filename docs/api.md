# API piano2score

Base : `/api` (même origine que le site, derrière CloudFront). JSON UTF-8, `Cache-Control: no-store`.
Requêtes autres que GET : `Content-Type: application/json`, `Origin: https://piano2score.optrail.eu`,
`x-amz-content-sha256: <sha256 hex du corps>` (signature OAC de CloudFront vers la Function URL).
Identité : cookie `__Host-p2s` (HttpOnly, Secure, SameSite=Lax), selon `AUTH_MODE` :

- **`open` (défaut)** : sans compte ni email. Toute route non publique crée au besoin une identité anonyme
  (96 bits aléatoires, `uid.iat.hmac` signé HMAC-SHA256, 30 jours glissants, réémis au plus une fois par
  jour) ; « Mes partitions » = les tâches de ce jeton. Perdre le cookie, c'est perdre l'accès à ses tâches.
- **`email`** (gardé pour le réactiver) : une route non publique exige une session d'une adresse **toujours**
  présente dans `ALLOWED_EMAILS` (sinon `unauthenticated` 401). Un cookie d'un mode ne vaut rien dans l'autre.

## Erreurs

`{"error": "<code>"}` (et `"field"` pour `invalid_input`) :

| Code | HTTP | Sens |
|---|---|---|
| `unauthenticated` | 401 | mode email : pas de session valide |
| `bad_origin` | 403 | Origin ou Content-Type refusé |
| `bot_check_failed` | 403 | Turnstile absent ou refusé (création de tâche ; login en mode email) |
| `not_found` | 404 | tâche inconnue (ou d'une autre identité) ; routes de connexion en mode open |
| `upload_missing` | 409 | `start` avant la fin du dépôt S3 |
| `job_running` | 409 | suppression d'une tâche en cours |
| `invalid_input` | 422 | champ invalide |
| `too_large` | 422 | fichier > `max_bytes` (300 Mo) |
| `too_long` | 422 | durée annoncée > `max_seconds` (600 s) |
| `rate_limited` | 429 | mode email : trop de demandes de lien (3/h par adresse, 10/h par IP) |
| `quota_exceeded` | 429 | tâches du jour épuisées pour cette identité (`JOBS_PER_DAY`, 5) |
| `ip_quota_exceeded` | 429 | tâches du jour épuisées pour cette IP (`JOBS_PER_DAY_IP`, 10 ; IPv6 par /64) |
| `service_busy` | 429 | plafond global du jour atteint (`JOBS_PER_DAY_ALL`, 40) |

Plafonds par jour UTC, comptés à la création. L'IP vient de `CloudFront-Viewer-Address` et n'est jamais
stockée en clair : clé `HMAC(SESSION_SECRET, ip)` (compteur effacé par TTL après 48 h).

## Identité

- `GET /api/me` → `{"mode": "open"|"email", "email" (null en mode open), "limits": {"max_seconds",
  "max_bytes", "jobs_per_day", "result_hours"}, "jobs_today"}`. En mode open, c'est l'appel du chargement
  qui pose le cookie anonyme.

Mode email seulement (404 `not_found` en mode open) :

- `POST /api/login` — public. `{"email", "turnstile"}` → **204**, toujours, que l'adresse soit autorisée
  ou non (on ne révèle pas la liste). Mail envoyé aux seules adresses autorisées (lien 15 min, usage unique).
- `POST /api/auth` — public. `{"t"}` → **200** `{"email"}`, pose le cookie.
- `POST /api/logout` — public. → **204**, efface le cookie.

## Tâches

`Job` : `{"id", "status", "title", "composer", "filename", "duration", "error", "created", "started",
"finished", "expires"}` ; `running` ajoute `eta_seconds` (≈ durée audio × 1,0 + 30 s) et `elapsed_seconds` ;
`done` ajoute `files` (`pdf`, `musicxml`, `midi`, `preview` : URL S3 présignées, 1 h) et `warnings`
(`fallback` : repli music21 ; `review` : passages incertains).

`status` : `awaiting_upload` → `queued` → `running` → `done` | `failed` ; `expired` après `expires`
(48 h). `error` (si `failed`) : `too_long`, `unreadable`, `timeout`, `internal`, `upload_missing`, `expired`.

1. `POST /api/jobs` `{"filename", "size", "turnstile", "duration"?, "title"?, "composer"?, "lang"?}` → **201**
   `{"job": Job, "upload": {"url", "fields"}}`. `turnstile` : jeton Cloudflare Turnstile, à usage unique,
   exigé à chaque création. Puis plafonds du jour : identité, IP, global (une unité prise est rendue si un
   plafond suivant refuse). Extensions : mp3, wav, flac,
   ogg, oga, opus, m4a, aac, mp4, m4v, mov, webm, mkv. `duration` (lue par le navigateur) permet un refus
   immédiat ; le worker la revérifie (ffprobe). `lang` : `"fr"` (défaut, aussi si absent ou `null`) ou `"en"`,
   langue du site transmise au worker pour les textes imprimés sur la partition (pied de page « Transcription
   automatique piano2score » / « Automatic transcription by piano2score », sommaire, titre par défaut) ;
   autre valeur → 422 `invalid_input` (`field: "lang"`).
2. Le navigateur dépose le fichier : `POST upload.url` en `multipart/form-data` (`fields` puis `file`),
   valable 15 min, taille bornée par S3.
3. `POST /api/jobs/{id}/start` `{}` → **200** `Job` (`queued`) ; idempotent. Invoque le worker en asynchrone.
4. `GET /api/jobs/{id}` → `Job` (sondage toutes les 4 s côté front). `GET /api/jobs` → `{"jobs": Job[]}` (20 dernières).
5. `DELETE /api/jobs/{id}` `{}` → **204** : supprime tout de suite le dépôt, les résultats et la tâche.
