# Déploiement de piano2score sur piano2score.optrail.eu

État au 17/12/2026 : tout est prêt pour `AWS_PROFILE=optrail scripts/deploy.sh` depuis le poste du
fondateur ; rien n'a encore été appliqué sur AWS. Même philosophie que flair (`flair.optrail.eu`) : même
compte et même région, OpenTofu avec état dans le bucket d'Optrail, DNS Cloudflare, déploiement manuel
depuis le poste du fondateur avec garde-fous, CI GitHub Actions aux actions épinglées par SHA.

## 1. Architecture

```
navigateur ── https://piano2score.optrail.eu ── CloudFront (ACM us-east-1, en-têtes de sécurité, CSP)
   │                      ├─ /*      → S3 privé piano2score-site-<compte> (OAC) : SPA Svelte 5 (PWA)
   │                      └─ /api/*  → Function URL (OAC, AWS_IAM) → Lambda piano2score-api (zip, 256 Mo)
   │                                       │  DynamoDB piano2score (tâches, quotas ; TTL)
   │                                       │  Turnstile (siteverify) ; SES en mode email seulement
   │                                       └─ invocation asynchrone ─→ Lambda piano2score-worker
   │                                                                  (image ECR arm64, 5 Go, 15 min)
   └─ POST présigné (dépôt) / GET présignés (résultats) ─→ S3 privé piano2score-data-<compte>
                                                          uploads/ (≤ 1 j) · results/ (2 j)
```

| Point | flair | piano2score | Pourquoi |
|---|---|---|---|
| Compte, région | 698766075762, eu-north-1 | idem (`allowed_account_ids`) | même facture, même outillage |
| État Tofu | `flair/prod.tfstate` | `piano2score/prod.tfstate`, même bucket, verrou S3 | état séparé, aucun risque croisé |
| Noms | `flair-*` | `piano2score-*` | noms uniques dans le compte |
| Site | S3 privé + CloudFront OAC, fonction SPA | idem | |
| API | Lambda zip stdlib + boto3, Function URL derrière CloudFront (OAC) | idem | |
| Calcul | dans la Lambda API | **Lambda image conteneur arm64** | torch + ONNX Runtime + modèles ≈ 1,4 Go compressés (zip limité à 250 Mo) |
| Asynchrone | jobs planifiés | API → `Invoke(Event)` → worker ; état en DynamoDB ; sondage | 10 min d'audio ≈ 7 min de calcul, au-delà de CloudFront (30 s) |
| DynamoDB | provisionné 25/25 (free tier) | **à la demande** | le free tier provisionné de la région est déjà pris par flair |
| Fichiers | bucket versionné (questions) | bucket non versionné, cycle de vie 1 j / 2 j | œuvres protégées : on ne garde rien |
| Connexion | lien mail SES + Turnstile, inscription ouverte | **aucune** (`AUTH_MODE=open`) : cookie anonyme signé ; Turnstile + plafonds par cookie, IP hachée et global à chaque création. Mode `email` (lien SES, liste `ALLOWED_EMAILS`) gardé, réactivable | pas de compte ni d'email à gérer ; la facture reste bornée par le plafond global |
| Concurrence réservée | 5 | 2 (API) + 2 (worker) | protège le compte partagé et la facture |
| Journaux | 30 j | 14 j, sans email, IP, jeton ni nom de fichier | |
| YouTube | — | **aucun** : dépôt de fichier seulement | les IP AWS sont bloquées par YouTube, et ses CGU interdisent le téléchargement |

Déroulé d'une tâche (contrat : `docs/api.md`) : `POST /api/jobs` (Turnstile et plafonds vérifiés, tâche `awaiting_upload`,
POST S3 présigné 15 min, taille ≤ 300 Mo imposée par S3) → le navigateur dépose le fichier directement sur S3
(CORS limité à l'origine du site) → `POST /api/jobs/{id}/start` (HEAD de l'objet, `queued`, invocation
asynchrone) → le worker passe la tâche à `running` (écriture conditionnelle : un événement rejoué ne relance
rien), vérifie la durée (ffprobe, 600 s max), lance `p2s` dans un sous-processus avec un délai égal au temps
Lambda restant moins 45 s, dépose PDF, MusicXML, MIDI et aperçu sous `results/`, **supprime le fichier
source**, écrit `done` ou `failed`. Le front sonde toutes les 4 s et affiche une progression estimée
(durée audio × 1,0 + 30 s). Un worker tué (mémoire, délai) n'écrit rien : l'API déclare la tâche `timeout`
à la lecture au-delà de 15 min + 2 min et journalise `job_lost` (alarme). Les invocations en surnombre
attendent dans la file interne de Lambda (3 h max, puis `expired`). Aucune relance automatique.

## 2. Image du worker

`worker/Dockerfile`, trois étapes depuis `python:3.13-slim-bookworm` :

1. **base** : ffmpeg, libcairo2, PyTorch **CPU** (index `download.pytorch.org/whl/cpu`, sans CUDA),
   `worker/requirements.txt` (versions figées du `.venv` de référence, installées `--no-deps`), DuET et
   Explore This! à des commits figés, le paquet `piano2score`.
2. **export** : `scripts/export_transkun_onnx.py` et `scripts/export_duet_onnx.py` génèrent les modèles ONNX
   à partir des poids officiels (Transkun dans la roue, DuET sur Hugging Face) ; l'empreinte des poids DuET
   est vérifiée (`weights_sha256` = `89e07104…`) ; checkpoints Beat This! et Explore This! (empreinte vérifiée
   par `meter_robust`). Les modèles exportés en amd64 sont **identiques octet pour octet** à ceux de
   `data/models/onnx` (md5 vérifiés) ; en arm64, l'essai de fumée de `deploy.sh` valide la sortie.
3. **runtime** : base + modèles + `worker/*.py` ; `HOME=/tmp`, `HF_HUB_OFFLINE=1`, byte-code précompilé ;
   aucun accès réseau sortant nécessaire (vérifié avec `--network none --read-only`).

### 2.1 Taille (mesurée, amd64)

| | Mo |
|---|---:|
| image décompressée | 4 550 |
| image compressée (poussée sur ECR) | 1 390 |
| dont site-packages | 1 800 (torch 810, music21 115, scipy 110, pandas 80, onnxruntime 80) |
| dont modèles ONNX | 466 (encodeur DuET 303, décodeur 126, Transkun 55) |
| dont checkpoints Beat This! + Explore This! | 152 |

Lambda accepte 10 Go décompressés. L'arm64 est un peu plus léger (torch aarch64 sans MKL).

### 2.2 PyTorch

torch reste importé par Beat This! et Explore This! (règle de mesure v4, réseaux PyTorch) et par les
utilitaires du paquet DuET (`build_window`, `Score`, tenseurs d'interface du chemin ONNX). Le supprimer
demande d'exporter Beat This! (fait : `scripts/export_beats_onnx.py`, sortie identique, mais non branché),
de réécrire la grille d'Explore This! en numpy et de vendre les utilitaires DuET sans torch : quelques jours
(phase 4 du chantier Rust), pour un gain de ≈ 800 Mo d'image et ≈ 2 s de démarrage à froid. Non fait :
la version CPU minimale suffit. Exclus de l'image : yt-dlp, deno, outils d'export ONNX, tensorboard, ncls.

## 3. Dimensionnement (mesuré)

Extrait de 10 min (MAESTRO 2014, mp3 192 kb/s), image du worker dans les conditions de Lambda
(`--read-only`, `/tmp` seul inscriptible, `--network none`), x86 4 cœurs :

| Configuration | ≈ Lambda | durée | RTF | pic RSS |
|---|---|---:|---:|---:|
| 4 CPU, 7 Go | 7 168 Mo (4 vCPU) | 400 s | 0,67 | 3,0 Go |
| 2 CPU, 4 Go | 3 584 Mo (2 vCPU) | 492 s | 0,82 | 3,0 Go |
| `.venv` hors conteneur, 4 cœurs | | 391 s | 0,65 | 3,0 Go |
| extrait synthétique de 12 s (essai de fumée) | | 24 s | — | 2,6 Go |

Détail 4 CPU : transcription 211 s, temps 50 s, partition 128 s, gravure 9 s (2 CPU : 263 / 53 / 165 / 9 s).
La mémoire est dominée par les sessions ONNX Runtime chargées (≈ 2,6 Go dès 12 s d'audio) ; elle croît
peu avec la durée. Doubler les cœurs ne gagne que 19 % (décodage DuET séquentiel, Beat This! peu parallèle).

Choix : **5 120 Mo** (≈ 3 vCPU, le CPU suit la mémoire sur Lambda ; `P2S_THREADS=3`) : pic mesuré 3,0 Go,
marge 1,7× ; ≈ 440-450 s attendues pour 10 min d'audio, et ≈ 20 % moins cher par minute d'audio que 7 Go
(Go-s : 5 × 445 contre 7 × 400). 4 Go (2 vCPU) serait encore moins cher mais trop juste en mémoire.
**Durée maximale 10 min** : ≈ 450 s, soit une marge de près de 2× sous la limite de 900 s (moins 45 s de
marge d'écriture) pour absorber des cœurs Graviton plus lents, un démarrage à froid (≈ 10-30 s pour tirer
1,4 Go) et les pièces denses. L'essai de fumée de `deploy.sh` affiche le RTF réel sur Lambda :
si un enregistrement de 10 min dépasse 700 s, passer `worker_memory_mb` à 7 168 (4 vCPU) ou baisser
`max_seconds`. Stockage éphémère : 3 Go (fichier ≤ 300 Mo + WAV ≈ 5 Mo/min + sorties).

## 4. Coûts estimés (tarifs publics eu-north-1, à vérifier)

Lambda arm64 : 0,0000133334 $/Go-s.

| Poste | Calcul | Coût |
|---|---|---:|
| 1 min d'audio | (0,74 × 60 s + ≈ 3 s de démarrage réparti) × 5 Go × 0,0000133334 | **≈ 0,0032 $ (0,3 ct)** |
| pièce de 3 min | ≈ 165 s × 5 Go | ≈ 0,011 $ |
| pièce de 10 min | ≈ 470 s × 5 Go | ≈ 0,031 $ |
| plafond global du jour | 40 tâches × 10 min | ≤ 1,3 $/jour |
| ECR | 3 images × 1,4 Go × 0,10 $/Go-mois | ≈ 0,42 $/mois |
| alarmes | 3 × 0,10 $ (les 10 gratuites sont prises par Optrail et flair) | 0,30 $/mois |
| API, DynamoDB à la demande, S3, CloudFront, journaux (SES en mode email) | faible trafic | < 0,10 $/mois |

Fixe ≈ 0,8 $/mois ; usage ≈ 0,3 ct par minute d'audio (×1,3 si les cœurs Graviton sont plus lents).
L'alarme `piano2score-worker-usage` prévient au-delà de 3 h de calcul sur 24 h (≈ 0,7 $).

## 5. Sécurité

- Accès (`AUTH_MODE`, variable Tofu `auth_mode`, `AUTH_MODE=` dans `infra/prod.env`) :
  - **open** (défaut) : pas de compte. Identité anonyme créée à la première visite : 96 bits aléatoires dans
    le cookie `__Host-p2s` (HttpOnly, Secure, SameSite=Lax, 30 jours glissants), signé HMAC (clé générée par
    Tofu, gardée dans l'état chiffré). « Mes partitions » = tâches de ce jeton. Les routes de connexion
    répondent 404 et aucune ressource SES n'est créée.
  - **email** (réactivable) : lien mail (15 min, usage unique, haché en base) + Turnstile + limites (3/h par
    adresse, 10/h par IP) ; mail envoyé aux seules adresses de `ALLOWED_EMAILS` (réponse identique sinon) ;
    une adresse retirée de la liste perd sa session à la requête suivante. Un cookie anonyme n'y vaut rien.
- Création de tâche (le service étant public) : Turnstile obligatoire à chaque fois (jeton à usage unique),
  puis plafonds du jour UTC : 5 par jeton (`jobs_per_day`), 10 par IP (`jobs_per_day_ip`, IPv6 par /64,
  IP de `CloudFront-Viewer-Address` hachée en HMAC avec une clé dérivée du secret de session, jamais
  stockée en clair, compteur effacé à 48 h), 40 au total (`jobs_per_day_all`). Effacer ses cookies ne
  contourne que le premier ; le plafond global borne la facture quoi qu'il arrive (≤ 1,3 $/jour).
- CSRF : Origin + Content-Type JSON exigés hors GET ; OAC de CloudFront vers la Function URL (AWS_IAM) :
  l'API n'est joignable que par la distribution.
- Concurrence : 2 workers simultanés au plus ; 2 exécutions réservées pour l'API. Durée (600 s) et taille
  (300 Mo) maximales inchangées.
- Fichiers : bucket privé, TLS obligatoire, propriété « BucketOwnerEnforced », pas de versionnement ;
  clés `uploads|results/<uid opaque>/<id>/…` ; dépôt par POST présigné à clé imposée et taille bornée ;
  liens de téléchargement présignés d'1 h ; isolement par utilisateur vérifié en test. Source supprimée
  dès la fin du calcul ; résultats supprimés à 48-72 h ou à la demande.
- IAM au plus juste : l'API ne peut qu'écrire `uploads/*`, lire/supprimer `uploads/*` et `results/*`,
  invoquer le worker ; le worker ne peut que lire/supprimer `uploads/*` et écrire `results/*`.
- Le worker traite des fichiers arbitraires avec ffmpeg : il tourne isolé (microVM Lambda, système de
  fichiers en lecture seule hors /tmp, sous-processus avec délai), sans autre droit que ceux ci-dessus.
- CSP stricte (reprise de flair) : seul ajout, l'hôte du bucket de données pour le dépôt et l'aperçu.
- Déploiement : mêmes garde-fous que flair (profil ≠ default, compte vérifié, commit poussé et CI verte,
  worktree jetable, relecture des changements depuis le dernier déploiement, builds sans secrets ni session
  AWS, essai de fumée de l'image puis du worker sur Lambda, smoke public).

## 6. Licences et mentions

Usage **non commercial** uniquement : poids DuET CC BY-NC 4.0, poids Transkun entraînés sur MAESTRO
(CC BY-NC-SA 4.0). Code : Transkun MIT, Beat This! et Explore This! MIT (poids Beat This! : licence non
précisée, à vérifier avant tout autre usage), Verovio LGPL-3.0 (bibliothèque non modifiée, utilisée comme
module : pas d'obligation de publier le service), ONNX Runtime MIT, PyTorch BSD, music21 BSD. Le service
est ouvert sans compte, gratuit, sans publicité ; la page `/mentions-legales` du site reprend ces points et la
politique de conservation (rien gardé au-delà de 72 h, aucun entraînement sur les fichiers), le cookie
anonyme et les plafonds par IP hachée. Éditeur affiché : Optrail (optrail.eu), sans nom ni email personnel.

## 7. Check-list de mise en service (fondateur)

1. **Quota de concurrence Lambda** : `aws lambda get-account-settings` → il faut 4 exécutions réservables
   en plus de flair tout en gardant 10 non réservées (`deploy.sh` le vérifie). Sinon : Service Quotas →
   Lambda → Concurrent executions, demander 50 (eu-north-1).
2. **SES : facultatif.** Inutile en mode open (`AUTH_MODE=open`, défaut de `infra/prod.env`) : Tofu ne crée
   ni identité SES ni enregistrements DKIM/MAIL FROM (seul le DMARC est posé, il protège le domaine).
   Seulement si l'on repasse en `AUTH_MODE=email` : le compte est déjà sorti du bac à sable en eu-north-1
   pour flair ; après l'apply, attendre la vérification DKIM de `piano2score.optrail.eu`.
3. **Cloudflare** : jeton existant de flair (Zone.DNS:Edit sur optrail.eu) réutilisable. Turnstile : ajouter
   `piano2score.optrail.eu` au widget de flair, ou créer un widget dédié (clé de site et secret).
4. **Secrets** : `~/.config/piano2score/private.env` en `chmod 600` :
   `TURNSTILE_SITEKEY=…`, `TURNSTILE_SECRET=…`, `ALERT_EMAIL=…`, `CLOUDFLARE_API_TOKEN=…`
   (`ALLOWED_EMAILS=…` seulement en mode email). Turnstile est indispensable : il protège la création de
   tâches.
5. **Dépôt GitHub** : pousser sur `M-Garrigues/piano2score` ; la CI (`api`, `web`, `infra`, `worker`) doit
   être verte sur le commit déployé. Le job `worker` construit l'image complète (≈ 15-20 min).
6. **Poste** : Docker Desktop (arm64 natif sur Mac Apple Silicon, ≈ 10 Go libres, 6 Go de RAM allouée pour
   l'essai de fumée), tofu ≥ 1.10, aws ≥ 2, gh, node 22, jq.
7. `AWS_PROFILE=optrail scripts/deploy.sh` : premier passage = création du dépôt ECR, build de l'image
   (≈ 15 min la première fois), push (1,4 Go), apply complet (certificat ACM : quelques minutes).
8. Confirmer l'abonnement SNS reçu sur `ALERT_EMAIL` (alarmes).
9. Essai réel (fenêtre privée, sans connexion) : envoyer un enregistrement de 3 min puis de 10 min, relever la durée dans
   les journaux (`job_done`, `seconds`) et ajuster `worker_memory_mb` / `max_seconds` si besoin (§3).
10. Retour arrière : `scripts/deploy.sh <sha précédent>` (l'image est retrouvée sur ECR si elle fait partie
    des 3 dernières, sinon reconstruite).

## 8. Limites et suites

- Progression estimée (pas de remontée d'étape depuis `p2s`) ; découpage en chapitres et options avancées
  de la CLI non exposés ; pas de notification par mail en fin de calcul.
- Démarrage à froid du worker non optimisé (pas de concurrence provisionnée : elle serait facturée en
  permanence).
- Retirer torch de l'image (§2.2) et passer la transcription en Rust (phase 2) réduiraient taille et coût.


## 9. Limite de mémoire Lambda du compte (18/12/2026)

Le premier déploiement a été refusé à 5120 Mo : le compte est plafonné à **3008 Mo** par fonction (limite
appliquée aux comptes récents ou peu utilisés). En attendant : worker à 3008 Mo (≈ 1,7 vCPU), durée audio
maximale 300 s, DuET sans pré-empaquetage ONNX. Pour revenir à 5120 Mo et 600 s : ouvrir un cas au support AWS
(Service limit increase → Lambda → « Function memory », eu-north-1, 10240 Mo), puis
`TF_VAR_worker_memory_mb=5120 TF_VAR_max_seconds=600` au déploiement (ou changer les défauts de
`infra/variables.tf`).

## 10. Apply interrompu (réseau coupé, veille du Mac)

Créer la distribution CloudFront prend 5 à 35 min. Si le réseau du Mac tombe pendant ce temps, tofu ne
peut ni sauver l'état ni lever son verrou S3, et la distribution existe sans être dans l'état.
`deploy.sh` s'en charge désormais :

- il tourne sous `caffeinate -i` sur macOS (le Mac ne s'endort pas, capot ouvert, sur secteur) ;
- s'il échoue avec un `errored.tfstate`, il le garde dans `~/.config/piano2score/` ;
- au lancement suivant, il lève le verrou orphelin, repousse cet état, puis importe la distribution
  (commentaire `piano2score`) si elle manque à l'état. Il suffit donc de relancer `scripts/deploy.sh`.

## 11. Déploiement automatique par GitHub Actions

Chaque push sur `main` dont la CI passe est déployé par `.github/workflows/deploy.yml`, qui lance le même
`scripts/deploy.sh` sur un runner arm64 (`ubuntu-24.04-arm`, natif comme le worker Lambda). Rollback :
Actions → deploy → Run workflow avec le commit voulu.

- **AWS sans clé** : le workflow endosse `gha-piano2score-deploy` par OIDC, seulement depuis la branche
  `main` de ce dépôt. Ce rôle n'agit que sur les ressources `piano2score-*`, sauf CloudFront et ACM, qui ne
  se restreignent pas par ressource à la création. Les rôles qu'il crée portent obligatoirement la limite
  `piano2score-boundary` (plafond des besoins de l'API et du worker) : il ne peut pas fabriquer de rôle
  plus puissant que lui. Le rôle et cette limite vivent dans `infra/bootstrap`, que seul le poste applique.
- **Secrets** : `TURNSTILE_SITEKEY`, `TURNSTILE_SECRET`, `ALERT_EMAIL`, `CLOUDFLARE_API_TOKEN` (et
  `ALLOWED_EMAILS` en mode email) sont des secrets du dépôt. `deploy.sh` les recopie depuis `private.env`
  à chaque déploiement depuis le poste : `private.env` reste la référence.
- **Image du worker** : étiquetée par l'empreinte de son contexte de build. Un commit qui ne touche ni
  `src/`, ni `worker/`, ni les scripts d'export réutilise l'image existante : déploiement en quelques
  minutes au lieu de 20 à 40.
- **Concurrence** : un seul déploiement à la fois côté GitHub ; un verrou d'état de moins de 90 min fait
  échouer un déploiement lancé depuis le poste pendant ce temps (et inversement).
- **Échec en CI avec état non sauvé** : l'artefact `errored-tfstate` du run contient l'état ; le déposer
  dans `~/.config/piano2score/errored.tfstate` (chmod 600) puis lancer `scripts/deploy.sh` depuis le poste.

Le poste reste nécessaire pour : l'amorce (premier déploiement, qui crée le rôle de la CI), toute
modification de `infra/bootstrap`, et le changement d'un secret.
