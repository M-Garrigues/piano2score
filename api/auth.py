"""Identité : cookie signé, Turnstile, IP hachée. Deux modes (AUTH_MODE) :
- open (défaut) : visiteur anonyme, identifié par un jeton aléatoire dans un cookie signé HMAC ;
- email (repris de flair) : lien de connexion par mail (SES), réservé à ALLOWED_EMAILS."""
from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import urllib.parse
import urllib.request

COOKIE = "__Host-p2s"
SESSION_MAX_AGE = 30 * 86400
LOGIN_TTL = 15 * 60

# ASCII strict (voir flair/api/auth.py : une adresse « a+:;,b@x » ne doit pas tomber sur le compte de a).
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
GMAIL = {"gmail.com", "googlemail.com"}


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def clean_email(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    e = raw.strip()
    return e if len(e) <= 254 and EMAIL_RE.match(e) else None


def normalize_email(email: str) -> str:
    """Forme d'unicité : minuscules, +tag retiré, points ignorés chez Gmail."""
    local, domain = email.strip().lower().rsplit("@", 1)
    local = local.split("+", 1)[0]
    if domain in GMAIL:
        local, domain = local.replace(".", ""), "gmail.com"
    return f"{local}@{domain}"


def uid_of(email: str) -> str:
    """Identifiant stable et opaque (pas d'email dans les clés S3 ni dans les journaux)."""
    return sha256("uid:" + normalize_email(email))[:24]


def mode() -> str:
    return "email" if os.environ.get("AUTH_MODE", "open") == "email" else "open"


def new_anon_uid() -> str:
    """Identité anonyme : 96 bits aléatoires, sans lien avec la personne."""
    return secrets.token_hex(12)


def allowed(email: str) -> bool:
    """Accès restreint (usage personnel et amis) : liste ALLOWED_EMAILS, séparée par des virgules."""
    allow = {normalize_email(e) for e in os.environ.get("ALLOWED_EMAILS", "").split(",") if "@" in e}
    return normalize_email(email) in allow


def new_token() -> tuple[str, str]:
    t = secrets.token_urlsafe(32)
    return t, sha256(t)


def _sign(purpose: str, msg: str) -> str:
    key = hmac.new(os.environ["SESSION_SECRET"].encode(), purpose.encode(), hashlib.sha256).digest()
    mac = hmac.new(key, msg.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).rstrip(b"=").decode()


def make_session(uid: str, now: int, purpose: str = "session") -> str:
    """purpose : "session" (mode email) ou "anon" (mode open) ; un cookie d'un mode ne vaut rien dans l'autre."""
    msg = f"{uid}.{now}"
    return f"{msg}.{_sign(purpose, msg)}"


def read_session_iat(value: str | None, now: int, purpose: str = "session") -> tuple[str, int] | None:
    """(uid, date d'émission) si le cookie est authentique et a moins de 30 jours."""
    if not value or value.count(".") != 2:
        return None
    uid, iat, mac = value.split(".")
    if not hmac.compare_digest(mac.encode(), _sign(purpose, f"{uid}.{iat}").encode()):
        return None
    try:
        age = now - int(iat)
    except ValueError:
        return None
    return (uid, int(iat)) if 0 <= age <= SESSION_MAX_AGE else None


def read_session(value: str | None, now: int, purpose: str = "session") -> str | None:
    r = read_session_iat(value, now, purpose)
    return r[0] if r else None


def session_cookie(value: str) -> str:
    return f"{COOKIE}={value}; Max-Age={SESSION_MAX_AGE}; Path=/; Secure; HttpOnly; SameSite=Lax"


def clear_cookie() -> str:
    return f"{COOKIE}=; Max-Age=0; Path=/; Secure; HttpOnly; SameSite=Lax"


def client_ip(headers: dict) -> str:
    """IP du visiteur d'après CloudFront-Viewer-Address (« ip:port »)."""
    raw = headers.get("cloudfront-viewer-address", "")
    return raw.rsplit(":", 1)[0] if ":" in raw else raw


def ip_key(ip: str) -> str:
    """IP hachée avec sel (HMAC, clé dérivée de SESSION_SECRET), jamais stockée en clair ; IPv6 regroupée par /64."""
    try:
        addr = ipaddress.ip_address(ip)
        norm = str(ipaddress.ip_network(f"{addr}/64", strict=False)) if addr.version == 6 else str(addr)
    except ValueError:
        norm = "unknown"
    return _sign("ip", norm)


def verify_turnstile(token: object, ip: str) -> bool:
    secret = os.environ.get("TURNSTILE_SECRET", "")
    host = urllib.parse.urlparse(os.environ.get("PUBLIC_URL", "")).hostname
    if secret == "dev":  # serveur local uniquement (scripts/dev_server.py), jamais sur un vrai domaine
        return host in ("localhost", "127.0.0.1")
    if not isinstance(token, str) or not token or not secret:
        return False
    data = urllib.parse.urlencode({"secret": secret, "response": token, "remoteip": ip}).encode()
    try:
        with urllib.request.urlopen("https://challenges.cloudflare.com/turnstile/v0/siteverify", data, timeout=5) as r:
            out = json.load(r)
    except OSError:
        return False
    return bool(out.get("success")) and out.get("hostname") == host
