"""HTTP : événement Function URL (payload v2) → route → réponse (repris de flair/api/web.py)."""
from __future__ import annotations

import base64
import json
import os
import re
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

import auth
import store


class ApiError(Exception):
    def __init__(self, status: int, code: str, field_name: str | None = None):
        super().__init__(code)
        self.status, self.code, self.field = status, code, field_name


def bad(field_name: str) -> ApiError:
    return ApiError(422, "invalid_input", field_name)


@dataclass
class Req:
    method: str
    path: str
    headers: dict
    query: dict
    body: dict
    cookies: dict
    ip: str
    now: datetime
    user: dict | None = None
    set_cookies: list[str] = field(default_factory=list)

    @property
    def ts(self) -> int:
        return int(self.now.timestamp())


@dataclass
class Resp:
    status: int
    body: object = None
    headers: dict = field(default_factory=dict)


# auth : "public" (aucune) ou "user" (mode email : session valide d'une adresse toujours autorisée ;
# mode open : identité anonyme, créée au besoin)
_ROUTES: list[tuple[str, re.Pattern, str, Callable]] = []


def route(method: str, pattern: str, auth_level: str = "user"):
    rx = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern) + "$")

    def deco(fn):
        _ROUTES.append((method, rx, auth_level, fn))
        return fn

    return deco


def log(msg: str, **kw) -> None:
    print(json.dumps({"msg": msg, **kw}, ensure_ascii=False, default=str))


def _parse(event: dict, now: datetime) -> Req:
    http = event["requestContext"]["http"]
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    body: object = {}
    if raw:
        try:
            body = json.loads(raw)
        except ValueError:
            raise ApiError(422, "invalid_input", "body")
    if not isinstance(body, dict):
        raise ApiError(422, "invalid_input", "body")
    cookies = {}
    for c in event.get("cookies") or []:
        k, _, v = c.partition("=")
        cookies[k.strip()] = v.strip()
    query = dict(event.get("queryStringParameters") or {})
    return Req(http["method"], event.get("rawPath", http.get("path", "/")), headers, query, body, cookies,
               auth.client_ip(headers), now)


def _check_origin(req: Req) -> None:
    """CSRF : toute requête autre que GET vient de notre origine, en JSON."""
    if req.method in ("GET", "HEAD"):
        return
    ctype = req.headers.get("content-type", "").split(";")[0].strip()
    if ctype != "application/json" or req.headers.get("origin") != os.environ["PUBLIC_URL"]:
        raise ApiError(403, "bad_origin")


ANON_REFRESH = 86400  # mode open : cookie réémis au plus une fois par jour (30 jours glissants)


def _load_user(req: Req, level: str) -> None:
    raw = req.cookies.get(auth.COOKIE)
    if auth.mode() == "open":
        # Visiteur anonyme : identité créée à la première requête qui en a besoin (GET /me au chargement).
        got = auth.read_session_iat(raw, req.ts, "anon")
        if got is None and level == "public":
            return
        uid, iat = got or (auth.new_anon_uid(), 0)
        if req.ts - iat >= ANON_REFRESH:
            req.set_cookies.append(auth.session_cookie(auth.make_session(uid, req.ts, "anon")))
        req.user = {"uid": uid, "email": None}
        return
    uid = auth.read_session(raw, req.ts)
    if uid:
        user = store.get_user(uid)
        # retiré de la liste ALLOWED_EMAILS : la session tombe aussitôt
        if user and auth.allowed(user["email"]):
            req.user = user
        else:
            req.set_cookies.append(auth.clear_cookie())
    if level != "public" and req.user is None:
        raise ApiError(401, "unauthenticated")


def _response(r: Resp, cookies: list[str]) -> dict:
    headers = {"cache-control": "no-store", **r.headers}
    out: dict = {"statusCode": r.status, "headers": headers, "cookies": cookies}
    if r.body is not None:
        headers.setdefault("content-type", "application/json; charset=utf-8")
        out["body"] = json.dumps(r.body, ensure_ascii=False, default=str)
    return out


def dispatch(event: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    t0 = time.monotonic()
    req = None
    try:
        req = _parse(event, now)
        _check_origin(req)
        path = req.path[4:] if req.path.startswith("/api") else req.path
        allowed = False
        for method, rx, level, fn in _ROUTES:
            m = rx.match(path)
            if not m:
                continue
            allowed = True
            if method != req.method:
                continue
            _load_user(req, level)
            res = fn(req, **m.groupdict())
            res = res if isinstance(res, Resp) else Resp(200, res)
            break
        else:
            raise ApiError(405 if allowed else 404, "not_found")
    except ApiError as e:
        body = {"error": e.code}
        if e.field:
            body["field"] = e.field
        res = Resp(e.status, body)
    except Exception:
        log("error", trace=traceback.format_exc(limit=8))
        res = Resp(500, {"error": "internal"})
    cookies = req.set_cookies if req else []
    # journaux sans query string, email, IP, jeton ni corps
    log("http", method=req.method if req else "?", route=(req.path if req else "?").split("?")[0],
        status=res.status, ms=int((time.monotonic() - t0) * 1000))
    return _response(res, cookies)
