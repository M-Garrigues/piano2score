#!/usr/bin/env bash
# Déploiement prod, en CI (.github/workflows/deploy.yml, après une CI verte sur main) ou depuis le poste
# du fondateur (amorce et secours, même méthode que flair) : commit EXACT dans un git
# worktree jetable → front → image du worker (arm64, essai de fumée local) → ECR → tofu apply →
# site sur S3 → invalidation → essai de fumée du worker sur Lambda → smoke public.
#
#   AWS_PROFILE=optrail scripts/deploy.sh            # déploie origin/main
#   AWS_PROFILE=optrail scripts/deploy.sh <commit>   # autre commit (poussé, CI verte) : sert aussi de rollback
#
# Config non secrète : infra/prod.env. Secrets : ~/.config/piano2score/private.env (600) :
#   TURNSTILE_SITEKEY, TURNSTILE_SECRET, ALERT_EMAIL, CLOUDFLARE_API_TOKEN
#   (+ ALLOWED_EMAILS si AUTH_MODE=email dans prod.env ; inutile en mode open, le défaut).
# tofu apply demande confirmation (AUTO_APPROVE=1 pour l'éviter).
# Depuis le poste, il applique aussi infra/bootstrap (rôle de la CI) et recopie ces secrets dans GitHub.
# En CI (GITHUB_ACTIONS=true) : identifiants AWS par OIDC, secrets en variables d'environnement.
# Prérequis : docker (buildx, arm64 natif sur Mac Apple Silicon), node/npm, tofu ≥ 1.10, aws ≥ 2, gh, curl, jq.
set -euo pipefail

# Le Mac ne doit pas s'endormir pendant l'apply (CloudFront : 5 à 35 min) : sinon réseau coupé,
# état non sauvegardé et verrou orphelin (repris automatiquement plus bas, mais autant l'éviter).
if [[ $(uname) == Darwin && -z ${P2S_CAFFEINATED:-} ]] && command -v caffeinate >/dev/null; then
  P2S_CAFFEINATED=1 exec caffeinate -i "$0" "$@"
fi

die() { echo "deploy: $*" >&2; exit 1; }
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
export AWS_PAGER=""

set -a
# shellcheck source=/dev/null
. "$repo/infra/prod.env"
set +a
export AWS_REGION=eu-north-1 AWS_DEFAULT_REGION=eu-north-1
in_ci=$([[ ${GITHUB_ACTIONS:-} == true ]] && echo 1 || true)
[[ -z $in_ci ]] || unset AWS_PROFILE # identifiants OIDC fournis par le workflow

# --- Compte : jamais le profil default (autre compte), jamais un compte pro ---------------------
[[ $in_ci || (${AWS_PROFILE:-} && $AWS_PROFILE != default) ]] || die "AWS_PROFILE=optrail requis (pas default)"
acct=$(aws sts get-caller-identity --query Account --output text) || die "session expirée : aws login --profile ${AWS_PROFILE:-?}"
[[ $acct == "$AWS_ACCOUNT" ]] || die "mauvais compte : $acct (attendu $AWS_ACCOUNT)"

# --- Secrets (jamais affichés) -------------------------------------------------------------------
secret_names=(TURNSTILE_SITEKEY TURNSTILE_SECRET ALERT_EMAIL CLOUDFLARE_API_TOKEN ALLOWED_EMAILS)
priv="$HOME/.config/piano2score/private.env"
if [[ -z $in_ci ]]; then
  [[ -f $priv && $(stat -f %Lp "$priv" 2>/dev/null || stat -c %a "$priv") == 600 ]] || die "$priv absent ou pas en 600"
  set -a
  # shellcheck source=/dev/null
  . "$priv"
  set +a
fi
case "${TURNSTILE_SITEKEY:-}" in "" | [123]x0000*) die "TURNSTILE_SITEKEY absente ou clé de test" ;; esac
case "${TURNSTILE_SECRET:-}" in "" | dev | [123]x0000*) die "TURNSTILE_SECRET absent ou clé de test" ;; esac
AUTH_MODE=${AUTH_MODE:-open}
[[ $AUTH_MODE == open || $AUTH_MODE == email ]] || die "AUTH_MODE : open ou email"
[[ ${ALERT_EMAIL:-} && ${CLOUDFLARE_API_TOKEN:-} ]] || die "ALERT_EMAIL ou CLOUDFLARE_API_TOKEN manquant"
[[ $AUTH_MODE == open || ${ALLOWED_EMAILS:-} ]] || die "ALLOWED_EMAILS manquant (AUTH_MODE=email)"
# Les builds (scripts npm) ne voient aucun secret, ni la session AWS.
nobuild=(-u AWS_PROFILE -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY -u AWS_SESSION_TOKEN -u GH_TOKEN)
for v in "${secret_names[@]}"; do nobuild+=(-u "$v"); done
if [[ -z $in_ci ]]; then
  while IFS= read -r v; do nobuild+=(-u "$v"); done < <(sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' "$priv")
fi

# --- Concurrence Lambda : compte partagé avec Optrail et flair ----------------------------------
# AWS exige 10 exécutions non réservées ; on en réserve 2 (API) + 2 (worker).
reserved_now=0
for f in piano2score-api piano2score-worker; do
  r=$(aws lambda get-function-concurrency --function-name "$f" --query ReservedConcurrentExecutions --output text 2>/dev/null || echo 0)
  [[ $r =~ ^[0-9]+$ ]] && reserved_now=$((reserved_now + r))
done
unreserved=$(aws lambda get-account-settings --query AccountLimit.UnreservedConcurrentExecutions --output text)
((unreserved - (4 - reserved_now) >= 10)) || die "quota de concurrence Lambda insuffisant ($unreserved non réservées) : demander une hausse (docs/deploiement.md §7)"

# --- Commit : poussé, CI verte -----------------------------------------------------------------------
git -C "$repo" fetch -q origin
SHA=$(git -C "$repo" rev-parse --verify "${1:-origin/main}^{commit}")
grep -q . < <(git -C "$repo" branch -r --contains "$SHA") || die "$SHA n'est sur aucune branche poussée"
ci=$(gh run list --repo "$GITHUB_REPO" --workflow ci --commit "$SHA" --json conclusion --jq '.[0].conclusion // "absente"')
[[ $ci == success ]] || die "CI de $SHA : ${ci:-en cours}"
[[ $SHA == "$(git -C "$repo" rev-parse origin/main)" ]] || echo "⚠ $SHA n'est pas origin/main"
echo "déploiement de $SHA sur $acct/$AWS_REGION"

# --- Garde-fou : tout changement depuis le dernier déploiement est relu à la main -------------------
# `tofu init/plan`, npm et docker exécutent du code du dépôt sur ce poste, avec la session AWS ouverte.
last_file="$HOME/.config/piano2score/deployed-sha"
if last=$(cat "$last_file" 2>/dev/null) && git -C "$repo" cat-file -e "$last^{commit}" 2>/dev/null; then
  changed=$(git -C "$repo" diff --stat "$last" "$SHA" -- . ':(exclude)docs' ':(exclude)bench')
else
  changed="(premier déploiement : tout le dépôt)"
fi
if [[ -n $changed && -z $in_ci ]]; then # en CI, la relecture a eu lieu avant le push sur main
  printf 'Fichiers modifiés depuis le dernier déploiement (hors docs/, bench/) :\n%s\n' "$changed"
  read -r -p "Relus, et écrits par toi ? Tape « oui » : " ok || die "pas de terminal pour confirmer"
  [[ $ok == oui ]] || die "annulé"
fi

work=$(mktemp -d)
# en CI : déposé comme artefact du run (à repousser à la main : docs/deploiement.md §10)
saved_state=$([[ $in_ci ]] && echo "${RUNNER_TEMP:-/tmp}/errored.tfstate" || echo "$HOME/.config/piano2score/errored.tfstate")
cleanup() {
  # tofu écrit errored.tfstate dans infra/ du worktree jetable quand il n'a pas pu sauver l'état : on le garde
  if [[ -f $work/src/infra/errored.tfstate ]]; then
    cp "$work/src/infra/errored.tfstate" "$saved_state" && chmod 600 "$saved_state"
    echo "état non sauvegardé conservé dans $saved_state (docs/deploiement.md §10)" >&2
  fi
  git -C "$repo" worktree remove --force "$work/src" 2>/dev/null || true
  rm -rf "$work"
}
trap cleanup EXIT
git -C "$repo" worktree add -q --detach "$work/src" "$SHA"
src="$work/src"

# --- Front (seule la clé de site publique entre dans le build) -----------------------------------
(cd "$src/web" && env ${nobuild[@]+"${nobuild[@]}"} VITE_TURNSTILE_SITEKEY="$TURNSTILE_SITEKEY" \
  sh -c 'npm ci --ignore-scripts --no-audit --no-fund && npm run build')

# --- tofu ---------------------------------------------------------------------------------------------
export TF_VAR_turnstile_secret="$TURNSTILE_SECRET" TF_VAR_alert_email="$ALERT_EMAIL" \
  TF_VAR_auth_mode="$AUTH_MODE" TF_VAR_allowed_emails="${ALLOWED_EMAILS:-}" TF_VAR_cloudflare_api_token="$CLOUDFLARE_API_TOKEN" \
  TF_VAR_cloudflare_zone_id="$CLOUDFLARE_ZONE_ID" TF_VAR_domain="$DOMAIN"
tf() { tofu -chdir="$src/infra" "$@"; }
tf init -input=false >/dev/null

# --- Reprise d'un apply interrompu (réseau coupé, veille) : verrou orphelin, état non sauvé, CloudFront
# créée mais absente de l'état. Un seul déployeur (ce poste) : un verrou présent ici est forcément orphelin.
# Verrou de plus de 90 min (un apply dure moins) = orphelin ; plus récent = déploiement en cours ailleurs.
lock_key="piano2score/prod.tfstate.tflock"
lock_id=$(aws s3 cp "s3://optrail-tfstate-$AWS_ACCOUNT/$lock_key" - 2>/dev/null | jq -r '.ID // empty' || true)
if [[ -n $lock_id ]]; then
  lm=$(aws s3api head-object --bucket "optrail-tfstate-$AWS_ACCOUNT" --key "$lock_key" --query LastModified --output text)
  age=$(jq -n --arg lm "$lm" '(now - ($lm | sub("\\.[0-9]+"; "") | sub("\\+00:00$"; "Z") | fromdateiso8601)) | floor')
  ((age > 5400)) || die "état verrouillé depuis $((age / 60)) min : déploiement en cours ailleurs (CI ?)"
  echo "reprise : verrou d'état orphelin ($((age / 60)) min) levé"
  tf force-unlock -force "$lock_id" >/dev/null
fi
if [[ -z $in_ci && -f $saved_state ]]; then
  echo "reprise : état de l'échec précédent poussé dans S3"
  tf state push "$saved_state"
  mv "$saved_state" "$saved_state.pushed-$(date +%s)"
fi
if ! grep -qx 'aws_cloudfront_distribution.main' < <(tf state list 2>/dev/null); then
  orphan=$(aws cloudfront list-distributions --output text \
    --query "DistributionList.Items[?Comment=='piano2score'] | [0].Id" 2>/dev/null || true)
  if [[ $orphan == E* ]]; then
    echo "reprise : distribution CloudFront $orphan importée dans l'état"
    TF_VAR_worker_image=pending tf import -input=false aws_cloudfront_distribution.main "$orphan" >/dev/null
  fi
fi

# --- Poste seulement : rôle de déploiement de la CI (infra/bootstrap) et secrets recopiés dans GitHub --
if [[ -z $in_ci ]]; then
  tfb() { tofu -chdir="$src/infra/bootstrap" "$@"; }
  tfb init -input=false >/dev/null
  # Le fournisseur OIDC GitHub est unique par compte : on ne le crée que s'il n'existe pas déjà ailleurs.
  oidc="arn:aws:iam::$AWS_ACCOUNT:oidc-provider/token.actions.githubusercontent.com"
  create_oidc=true
  if aws iam get-open-id-connect-provider --open-id-connect-provider-arn "$oidc" >/dev/null 2>&1 &&
    ! grep -qxF 'aws_iam_openid_connect_provider.github[0]' < <(tfb state list 2>/dev/null); then
    create_oidc=false
  fi
  boot=(-input=false -var "github_repo=$GITHUB_REPO" -var "create_oidc_provider=$create_oidc")
  if [[ ${AUTO_APPROVE:-} == 1 ]]; then tfb apply "${boot[@]}" -auto-approve; else tfb apply "${boot[@]}"; fi
  for v in "${secret_names[@]}"; do
    if [[ -n ${!v:-} ]]; then printf '%s' "${!v}" | gh secret set "$v" --repo "$GITHUB_REPO"; fi
  done
  gh variable set DEPLOY_ENABLED --body 1 --repo "$GITHUB_REPO" # active le déploiement automatique
  echo "secrets recopiés dans GitHub ($GITHUB_REPO), déploiement automatique activé"
fi

# --- Image du worker : construite une fois par commit, essai de fumée local, poussée sur ECR -------
ecr_repo="piano2score-worker"
if ! aws ecr describe-repositories --repository-names "$ecr_repo" >/dev/null 2>&1; then
  echo "premier déploiement : création du dépôt ECR"
  TF_VAR_worker_image=pending tf apply -input=false -auto-approve \
    -target=aws_ecr_repository.worker -target=aws_ecr_lifecycle_policy.worker
fi
registry="$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com"
image="$registry/$ecr_repo"
# Étiquette = empreinte des seuls fichiers du contexte de build (.dockerignore) : un commit qui ne
# touche pas le worker réutilise l'image déjà poussée (le build arm64 prend 20 à 40 min).
itag="w-$(git -C "$repo" ls-tree -r "$SHA" -- .dockerignore pyproject.toml README.md src worker \
  scripts/export_transkun_onnx.py scripts/export_duet_onnx.py | git hash-object --stdin | cut -c1-16)"
digest=$(aws ecr describe-images --repository-name "$ecr_repo" --image-ids imageTag="$itag" \
  --query 'imageDetails[0].imageDigest' --output text 2>/dev/null || true)
if [[ $digest != sha256:* ]]; then
  # docker n'hérite d'aucune variable d'environnement : le build ne voit ni secrets ni session AWS.
  # buildx si présent ; sinon (docker CLI de Homebrew sans plugin buildx) builder classique, natif sur
  # Mac Apple Silicon (arm64) : il produit un manifeste simple, accepté par Lambda.
  if docker buildx version >/dev/null 2>&1; then
    docker buildx build --platform linux/arm64 --provenance=false --load -f "$src/worker/Dockerfile" \
      -t "$image:$itag" "$src"
  elif [[ $(uname -m) == arm64 ]]; then
    DOCKER_BUILDKIT=0 docker build -f "$src/worker/Dockerfile" -t "$image:$itag" "$src"
  else
    die "docker buildx absent : brew install docker-buildx (puis lien dans ~/.docker/cli-plugins)"
  fi
  # Essai de fumée local : il faut ≥ 6 Go dans la VM Docker (le calcul monte à ≈ 3-4,5 Go). En dessous,
  # le noyau tue le processus (code -9) : on saute l'essai local, l'essai sur Lambda (plus bas) fait foi.
  vm_mem=$(docker info --format '{{.MemTotal}}' 2>/dev/null || echo 0)
  if ((vm_mem >= 6000000000)); then
    docker run --rm --platform linux/arm64 --network none --read-only --tmpfs /tmp:rw,size=3g,exec \
      --memory 5g --entrypoint python "$image:$itag" smoke.py --max-rss-mb 4500 || die "essai de fumée de l'image raté"
  else
    echo "⚠ VM Docker à $((vm_mem / 1000000)) Mo (< 6 Go) : essai de fumée local sauté, l'essai sur Lambda fera foi"
  fi
  aws ecr get-login-password | docker login --username AWS --password-stdin "$registry" >/dev/null
  docker push -q "$image:$itag"
  digest=$(aws ecr describe-images --repository-name "$ecr_repo" --image-ids imageTag="$itag" \
    --query 'imageDetails[0].imageDigest' --output text)
fi
export TF_VAR_worker_image="$image@$digest"
echo "image du worker : $TF_VAR_worker_image"

if [[ $in_ci || ${AUTO_APPROVE:-} == 1 ]]; then tf apply -input=false -auto-approve; else tf apply; fi
SITE_BUCKET=$(tf output -raw site_bucket)
DISTRIBUTION=$(tf output -raw distribution_id)
URL=$(tf output -raw url)
WORKER=$(tf output -raw worker_function)

# --- Site : assets immuables d'abord (sans --delete : les onglets ouverts gardent leurs fichiers),
# puis les points d'entrée en no-cache, puis invalidation de ces seuls chemins.
aws s3 cp --recursive --only-show-errors "$src/web/dist/assets/" "s3://$SITE_BUCKET/assets/" \
  --cache-control "public, max-age=31536000, immutable"
aws s3 cp --recursive --only-show-errors --exclude 'assets/*' "$src/web/dist/" "s3://$SITE_BUCKET/" \
  --cache-control "no-cache"
aws s3 cp --only-show-errors "$src/web/dist/manifest.webmanifest" "s3://$SITE_BUCKET/manifest.webmanifest" \
  --cache-control "no-cache" --content-type "application/manifest+json" # type inconnu de la CLI
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION" \
  --paths "/index.html" "/sw.js" "/manifest.webmanifest" "/" >/dev/null

# --- Smoke : worker sur Lambda (vraie chaîne, extrait synthétique, ≈ 0,5 ct), puis site public -----
fail() { die "smoke raté ($1) : redéployer le commit précédent → scripts/deploy.sh <sha précédent>"; }
aws lambda wait function-updated-v2 --function-name "$WORKER"
aws lambda invoke --function-name "$WORKER" --cli-read-timeout 900 --payload '{"smoke": true}' \
  --cli-binary-format raw-in-base64-out "$work/smoke.json" >/dev/null || fail "invocation du worker"
jq -e '.missing == [] and .pdf_bytes > 0' "$work/smoke.json" >/dev/null || fail "worker : $(head -c 600 "$work/smoke.json")"
echo "worker : $(jq -c '{wall_s, peak_rss_mb, rtf: .timings.rtf_total}' "$work/smoke.json")"
[[ $(curl -s -o /dev/null -w '%{http_code}' "$URL/") == 200 ]] || fail "GET /"
if [[ $AUTH_MODE == open ]]; then
  # identité anonyme créée à la première visite : cookie signé, liste vide
  curl -s -D "$work/h" -o "$work/me.json" "$URL/api/me" >/dev/null || fail "GET /api/me"
  jq -e '.mode == "open" and .email == null' "$work/me.json" >/dev/null || fail "GET /api/me : $(head -c 300 "$work/me.json")"
  grep -qi '^set-cookie: __Host-p2s=.*HttpOnly' "$work/h" || fail "cookie anonyme absent"
  [[ $(curl -s -o /dev/null -w '%{http_code}' -X POST "$URL/api/login") == 403 ]] || fail "POST /api/login sans origine"
else
  [[ $(curl -s -o /dev/null -w '%{http_code}' "$URL/api/me") == 401 ]] || fail "GET /api/me sans cookie"
  [[ $(curl -s -o /dev/null -w '%{http_code}' "$URL/api/jobs") == 401 ]] || fail "GET /api/jobs sans cookie"
fi
[[ $in_ci ]] || printf '%s\n' "$SHA" >"$last_file"
echo "ok : $URL ($SHA)"
