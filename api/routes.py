"""Endpoints HTTP (contrat : docs/api.md)."""
from __future__ import annotations

import os
import re
import secrets
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal

import auth
import mail
import storage
import store
from web import ApiError, Req, Resp, bad, log, route

LANGS = ("fr", "en")
EXTENSIONS = {"mp3", "wav", "flac", "ogg", "oga", "opus", "m4a", "aac", "mp4", "m4v", "mov", "webm", "mkv"}
STALE_GRACE = 120          # s ajoutées au timeout du worker avant de déclarer une tâche perdue
QUEUE_MAX = 3 * 3600       # s : au-delà, une tâche jamais démarrée est abandonnée (âge max des événements)
RTF_ESTIMATE = 1.0         # durée de calcul ≈ durée audio × RTF + démarrage (docs/deploiement.md §3)
STARTUP_ESTIMATE = 30


def _int_env(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


def limits() -> dict:
    return {"max_seconds": _int_env("MAX_SECONDS", 600), "max_bytes": _int_env("MAX_BYTES", 300 * 2**20),
            "jobs_per_day": _int_env("JOBS_PER_DAY", 5), "result_hours": _int_env("RESULT_HOURS", 48)}


def _email_only() -> None:
    """Routes de connexion : inexistantes en mode open (AUTH_MODE, défaut open)."""
    if auth.mode() != "email":
        raise ApiError(404, "not_found")


def _day(req: Req) -> str:
    return req.now.strftime("%Y%m%d")


def _iso(ts: int | None) -> str | None:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds") if ts else None


def _clean(raw: object, limit: int, name: str) -> str:
    """Texte court : NFC, sans caractères de contrôle, ≤ limit."""
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise bad(name)
    t = "".join(c for c in unicodedata.normalize("NFC", raw) if unicodedata.category(c)[0] != "C").strip()
    if len(t) > limit:
        raise bad(name)
    return t


def _slug(title: str) -> str:
    s = unicodedata.normalize("NFKD", title)
    s = re.sub(r"[^A-Za-z0-9]+", "-", "".join(c for c in s if not unicodedata.combining(c))).strip("-")
    return s[:60] or "partition"


# --- Session ----------------------------------------------------------------------------------

@route("POST", "/login", "public")
def login(req: Req):
    _email_only()
    email = auth.clean_email(req.body.get("email"))
    if not email:
        raise bad("email")
    if not auth.verify_turnstile(req.body.get("turnstile"), req.ip):
        raise ApiError(403, "bot_check_failed")
    hour, ttl = req.now.strftime("%Y%m%d%H"), req.ts + 7200
    if not store.hit(f"ip#{auth.ip_key(req.ip)}#{hour}", 10, ttl) or \
            not store.hit(f"email#{auth.sha256(auth.normalize_email(email))}#{hour}", 3, ttl):
        raise ApiError(429, "rate_limited")
    if not auth.allowed(email):
        log("login_refused")  # même réponse : on ne révèle pas qui est autorisé
        return Resp(204)
    token, h = auth.new_token()
    store.put_login(h, email, req.ts + auth.LOGIN_TTL)
    mail.send_login(email, token)
    return Resp(204)


@route("POST", "/auth", "public")
def authenticate(req: Req):
    _email_only()
    t = req.body.get("t")
    if not isinstance(t, str) or not t:
        raise bad("t")
    row = store.take_login(auth.sha256(t))
    if not row or row["expires"] < req.ts or not auth.allowed(row["email"]):
        raise bad("t")
    uid = auth.uid_of(row["email"])
    store.put_user(uid, row["email"], req.now.date().isoformat())
    req.set_cookies.append(auth.session_cookie(auth.make_session(uid, req.ts)))
    return {"email": row["email"]}


@route("POST", "/logout", "public")
def logout(req: Req):
    _email_only()
    req.set_cookies.append(auth.clear_cookie())
    return Resp(204)


@route("GET", "/me")
def me(req: Req):
    lim = limits()
    r = store.table().get_item(Key={"pk": f"RATE#jobs#{req.user['uid']}#{_day(req)}", "sk": "-"}).get("Item")
    return {"mode": auth.mode(), "email": req.user.get("email"), "limits": lim, "jobs_today": int(r["c"]) if r else 0}


# --- Tâches -----------------------------------------------------------------------------------

def _view(req: Req, job: dict) -> dict:
    """Tâche telle que vue par le front ; états périmés résolus à la lecture."""
    uid, now = req.user["uid"], req.ts
    status, error = job["status"], job.get("error")
    timeout = _int_env("WORKER_TIMEOUT", 900)
    if status == "awaiting_upload" and now - job["created"] > storage.UPLOAD_TTL + 300:
        status, error = "failed", "upload_missing"
    elif status == "queued" and now - job.get("queued", now) > QUEUE_MAX:
        status, error = "failed", "expired"
    elif status == "running" and now - job.get("started", now) > timeout + STALE_GRACE:
        status, error = "failed", "timeout"  # le worker a été tué (délai ou mémoire) sans rien écrire
        if store.set_status(uid, job["id"], "failed", "running", error="timeout", finished=now):
            log("job_lost", job=job["id"])
    if status == "done" and now >= job["expires"]:
        status, error = "expired", None
    out = {k: job.get(k) for k in ("id", "title", "composer", "filename", "duration", "error")}
    out.update(status=status, error=error, created=_iso(job["created"]), started=_iso(job.get("started")),
               finished=_iso(job.get("finished")), expires=_iso(job["expires"]))
    if status == "running":
        d = float(job.get("duration") or 0)
        out["eta_seconds"] = int(d * RTF_ESTIMATE + STARTUP_ESTIMATE) if d else None
        out["elapsed_seconds"] = now - job["started"]
    if status == "done":
        stem = _slug(job.get("title") or os.path.splitext(job.get("filename") or "")[0])
        files = job.get("files") or {}
        out["files"] = {kind: storage.presign_download(uid, job["id"], name, f"{stem}{os.path.splitext(name)[1]}",
                                                       inline=kind == "preview")
                        for kind, name in files.items()}
        out["warnings"] = job.get("warnings") or []
    return out


def _get(req: Req, jid: str) -> dict:
    if not re.fullmatch(r"[0-9a-f]{19}", jid):
        raise ApiError(404, "not_found")
    job = store.get_job(req.user["uid"], jid)
    if not job:
        raise ApiError(404, "not_found")
    return job


@route("GET", "/jobs")
def list_jobs(req: Req):
    return {"jobs": [_view(req, j) for j in store.list_jobs(req.user["uid"])]}


@route("POST", "/jobs")
def create_job(req: Req):
    lim = limits()
    b = req.body
    title, composer = _clean(b.get("title"), 120, "title"), _clean(b.get("composer"), 120, "composer")
    filename = _clean(b.get("filename"), 200, "filename")
    lang = b.get("lang") or "fr"  # langue du site : textes imprimés sur la partition
    if lang not in LANGS:
        raise bad("lang")
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in EXTENSIONS:
        raise bad("filename")
    size = b.get("size")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        raise bad("size")
    if size > lim["max_bytes"]:
        raise ApiError(422, "too_large", "size")
    duration = b.get("duration")
    if duration is not None:
        if not isinstance(duration, (int, float)) or isinstance(duration, bool) or duration < 0:
            raise bad("duration")
        if duration > lim["max_seconds"] + 1:
            raise ApiError(422, "too_long", "duration")
    # Service public : Turnstile à chaque création, puis plafonds du jour (UTC) par identité, par IP
    # (hachée avec sel), et global (facture et concurrence du compte partagé). Une unité prise est
    # rendue si un plafond suivant refuse.
    if not auth.verify_turnstile(b.get("turnstile"), req.ip):
        raise ApiError(403, "bot_check_failed")
    uid, day, ttl = req.user["uid"], _day(req), req.ts + 2 * 86400
    caps = [(f"jobs#{uid}#{day}", lim["jobs_per_day"], "quota_exceeded"),
            (f"jobs#ip#{auth.ip_key(req.ip)}#{day}", _int_env("JOBS_PER_DAY_IP", 10), "ip_quota_exceeded"),
            (f"jobs#all#{day}", _int_env("JOBS_PER_DAY_ALL", 40), "service_busy")]
    for i, (key, cap, code) in enumerate(caps):
        if not store.hit(key, cap, ttl):
            for prev, _, _ in caps[:i]:
                store.unhit(prev)
            log("job_refused", reason=code)
            raise ApiError(429, code)
    jid = f"{int(req.now.timestamp() * 1000):011x}{secrets.token_hex(4)}"
    job = {"id": jid, "status": "awaiting_upload", "title": title, "composer": composer, "filename": filename,
           "ext": ext, "lang": lang,
           "size": size, "duration": Decimal(str(round(float(duration), 1))) if duration is not None else None,
           "created": req.ts, "expires": req.ts + lim["result_hours"] * 3600,
           "ttl": req.ts + lim["result_hours"] * 3600 + 86400}
    store.put_job(uid, {k: v for k, v in job.items() if v is not None})
    upload = storage.presign_upload(uid, jid, lim["max_bytes"])
    log("job_created", job=jid)
    return Resp(201, {"job": _view(req, store.get_job(uid, jid)), "upload": upload})


@route("POST", "/jobs/{jid}/start")
def start_job(req: Req, jid: str):
    job = _get(req, jid)
    uid = req.user["uid"]
    if job["status"] != "awaiting_upload":
        return _view(req, job)  # idempotent (double clic, nouvelle tentative réseau)
    size = storage.uploaded_size(uid, jid)
    if size is None:
        raise ApiError(409, "upload_missing")
    if size > limits()["max_bytes"]:
        raise ApiError(422, "too_large", "size")
    if store.set_status(uid, jid, "queued", "awaiting_upload", queued=req.ts, size=size):
        storage.invoke_worker({"uid": uid, "job": jid})
        log("job_queued", job=jid, bytes=size)
    return _view(req, store.get_job(uid, jid))


@route("GET", "/jobs/{jid}")
def get_job(req: Req, jid: str):
    return _view(req, _get(req, jid))


@route("DELETE", "/jobs/{jid}")
def delete_job(req: Req, jid: str):
    job = _get(req, jid)
    if job["status"] in ("queued", "running") and _view(req, job)["status"] in ("queued", "running"):
        raise ApiError(409, "job_running")
    storage.delete_job_files(req.user["uid"], jid)
    store.delete_job(req.user["uid"], jid)
    return Resp(204)
