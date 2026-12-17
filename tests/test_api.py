import re
from datetime import timedelta

import boto3
from conftest import NOW, Client, login

import auth


def _new_job(c, **kw):
    body = {"filename": "Prélude.mp3", "size": 1000, "duration": 95.5, "title": "Prélude", "turnstile": "x", **kw}
    return c.call("POST", "/api/jobs", body)


def _uid(c) -> str:
    return auth.read_session(c.cookies[auth.COOKIE], int(NOW.timestamp()), "anon")


# --- Mode open (défaut) : identité anonyme --------------------------------------------------------

def test_open_mode_creates_anonymous_signed_cookie(aws):
    c = Client()
    status, me = c.call("GET", "/api/me")
    assert status == 200 and me["mode"] == "open" and me["email"] is None
    assert me["limits"]["max_seconds"] == 600 and me["jobs_today"] == 0
    cookie = c.raw_cookies[0]
    assert cookie.startswith(f"{auth.COOKIE}=") and all(a in cookie for a in ("HttpOnly", "Secure", "SameSite=Lax"))
    uid = _uid(c)
    assert re.fullmatch(r"[0-9a-f]{24}", uid)
    assert c.call("GET", "/api/me")[0] == 200 and c.raw_cookies == []  # même identité, pas réémis
    assert _uid(c) == uid
    # cookie falsifié ou signé pour le mode email : nouvelle identité
    c.cookies[auth.COOKIE] = auth.make_session(uid, int(NOW.timestamp()), "session")
    c.call("GET", "/api/me")
    assert _uid(c) != uid


def test_open_mode_has_no_login_routes(aws):
    c = Client()
    assert c.call("POST", "/api/login", {"email": "ami@example.org", "turnstile": "x"})[0] == 404
    assert c.call("POST", "/api/auth", {"t": "x"})[0] == 404
    assert c.call("POST", "/api/logout", {})[0] == 404


def test_turnstile_required_on_job_creation(aws):
    c = Client()
    assert _new_job(c, turnstile="bad")[0:2] == (403, {"error": "bot_check_failed"})
    assert _new_job(c, turnstile=None)[0] == 403
    assert c.call("GET", "/api/me")[1]["jobs_today"] == 0


def test_csrf(aws):
    c = Client()
    body = {"filename": "a.mp3", "size": 10, "turnstile": "x"}
    assert c.call("POST", "/api/jobs", body, origin="https://evil.example")[1] == {"error": "bad_origin"}


def test_real_turnstile_refuses_dev_secret_on_public_domain():
    from conftest import real_verify_turnstile

    assert real_verify_turnstile("x", "1.2.3.4") is False


def test_job_validation(aws):
    c = Client()
    assert _new_job(c, filename="x.exe")[1] == {"error": "invalid_input", "field": "filename"}
    assert _new_job(c, size=400 * 2**20)[1]["error"] == "too_large"
    assert _new_job(c, duration=601.5)[1]["error"] == "too_long"
    assert _new_job(c, title="x" * 121)[1] == {"error": "invalid_input", "field": "title"}
    assert _new_job(c, size=True)[0] == 422
    assert _new_job(c, lang="de")[1] == {"error": "invalid_input", "field": "lang"}
    assert _new_job(c, lang=["en"])[1] == {"error": "invalid_input", "field": "lang"}


def test_job_lang_stored_default_fr(aws):
    c = Client()
    uid = None
    for lang, expected in ((None, "fr"), ("en", "en"), ("fr", "fr")):
        kw = {"lang": lang} if lang else {}
        status, out = _new_job(c, **kw)
        assert status == 201
        uid = uid or _uid(c)
        item = boto3.resource("dynamodb").Table("piano2score").get_item(
            Key={"pk": f"USER#{uid}", "sk": f"JOB#{out['job']['id']}"})["Item"]
        assert item["lang"] == expected


def test_daily_caps_per_token_ip_and_global(aws, monkeypatch):
    c = Client()
    assert [_new_job(c)[0] for _ in range(6)] == [201] * 5 + [429]
    assert _new_job(c)[1] == {"error": "quota_exceeded"}
    assert c.call("GET", "/api/me")[1]["jobs_today"] == 5
    # même IP, nouveaux cookies : plafond par IP (10)
    others = [Client() for _ in range(3)]
    codes = [_new_job(o)[0] for o in others for _ in range(3)]
    assert codes == [201] * 5 + [429] * 4
    assert _new_job(Client())[1] == {"error": "ip_quota_exceeded"}
    assert others[1].call("GET", "/api/me")[1]["jobs_today"] == 2 and others[2].call("GET", "/api/me")[1]["jobs_today"] == 0
    # IPv6 : même /64 = même compteur
    v6 = [Client(ip=f"2001:db8::{n}") for n in (1, 2, "ffff")]
    assert [_new_job(v6[i % 3])[0] for i in range(10)] == [201] * 10
    assert _new_job(v6[1])[1] == {"error": "ip_quota_exceeded"}
    # plafond global : unités rendues aux compteurs précédents
    monkeypatch.setenv("JOBS_PER_DAY_ALL", "20")
    late = Client(ip="198.51.100.9")
    assert _new_job(late)[1] == {"error": "service_busy"}
    assert late.call("GET", "/api/me")[1]["jobs_today"] == 0
    monkeypatch.setenv("JOBS_PER_DAY_ALL", "40")
    assert _new_job(late)[0] == 201
    # lendemain : compteurs neufs
    tomorrow = Client(NOW + timedelta(days=1))
    tomorrow.cookies = c.cookies
    assert _new_job(tomorrow)[0] == 201


def test_ip_never_stored_in_clear(aws):
    _new_job(Client())
    items = boto3.resource("dynamodb").Table("piano2score").scan()["Items"]
    assert items and not any("203.0.113.7" in str(i) for i in items)
    assert auth.ip_key("203.0.113.7") != auth.sha256("203.0.113.7")  # salé


def test_upload_start_and_isolation(aws):
    c = Client()
    status, out = _new_job(c)
    assert status == 201
    job, up = out["job"], out["upload"]
    assert job["status"] == "awaiting_upload" and re.fullmatch(r"[0-9a-f]{19}", job["id"])
    uid = _uid(c)
    assert up["fields"]["key"] == f"uploads/{uid}/{job['id']}/source"
    assert up["url"] == "https://p2s-data-test.s3.eu-north-1.amazonaws.com/"  # hôte autorisé par la CSP (cdn.tf)
    assert c.call("POST", f"/api/jobs/{job['id']}/start", {})[1] == {"error": "upload_missing"}
    boto3.client("s3").put_object(Bucket="p2s-data-test", Key=up["fields"]["key"], Body=b"x" * 1000)
    status, j = c.call("POST", f"/api/jobs/{job['id']}/start", {})
    assert status == 200 and j["status"] == "queued"
    assert aws == [{"uid": uid, "job": job["id"]}]
    c.call("POST", f"/api/jobs/{job['id']}/start", {})  # idempotent : pas de seconde invocation
    assert len(aws) == 1
    other = Client()
    assert other.call("GET", f"/api/jobs/{job['id']}")[0] == 404
    assert other.call("GET", "/api/jobs")[1] == {"jobs": []}
    assert c.call("GET", "/api/jobs")[1]["jobs"][0]["id"] == job["id"]
    assert c.call("DELETE", f"/api/jobs/{job['id']}", {})[1] == {"error": "job_running"}


def test_lost_jobs_are_reported(aws):
    import store

    c = Client()
    jid = _new_job(c)[1]["job"]["id"]
    uid = _uid(c)
    later = Client(NOW + timedelta(minutes=21))
    later.cookies = c.cookies
    assert later.call("GET", f"/api/jobs/{jid}")[1]["error"] == "upload_missing"
    store.set_status(uid, jid, "running", "awaiting_upload", started=int(NOW.timestamp()))
    j = later.call("GET", f"/api/jobs/{jid}")[1]
    assert (j["status"], j["error"]) == ("failed", "timeout")
    assert store.get_job(uid, jid)["status"] == "failed"


# --- Mode email (AUTH_MODE=email), gardé pour pouvoir le réactiver ---------------------------------

def test_email_mode_refuses_unknown_email_silently(aws, email_mode, capsys):
    c = Client()
    assert c.call("POST", "/api/login", {"email": "inconnu@example.org", "turnstile": "x"})[0] == 204
    assert "connexion?t=" not in capsys.readouterr().out
    assert c.call("GET", "/api/me")[0] == 401
    assert c.call("GET", "/api/jobs")[0] == 401


def test_email_mode_login_flow_and_normalized_allowlist(aws, email_mode, capsys):
    c = Client()
    login(c, "moimeme+p2s@gmail.com", capsys)  # Moi.Meme@gmail.com autorisé : points et +tag ignorés
    status, me = c.call("GET", "/api/me")
    assert status == 200 and me["email"] == "moimeme+p2s@gmail.com" and me["mode"] == "email"
    assert _new_job(c)[0] == 201
    assert c.call("POST", "/api/logout", {})[0] == 204
    assert c.call("GET", "/api/me")[0] == 401


def test_email_mode_token_is_single_use_and_expires(aws, email_mode, capsys):
    c = Client()
    c.call("POST", "/api/login", {"email": "ami@example.org", "turnstile": "x"})
    token = re.search(r"connexion\?t=(\S+)", capsys.readouterr().out).group(1)
    late = Client(NOW + timedelta(minutes=16))
    assert late.call("POST", "/api/auth", {"t": token})[1] == {"error": "invalid_input", "field": "t"}
    c.call("POST", "/api/login", {"email": "ami@example.org", "turnstile": "x"})
    token = re.search(r"connexion\?t=(\S+)", capsys.readouterr().out).group(1)
    assert c.call("POST", "/api/auth", {"t": token})[0] == 200
    assert Client().call("POST", "/api/auth", {"t": token})[0] == 422


def test_email_mode_removed_from_allowlist_loses_session(aws, email_mode, capsys, monkeypatch):
    c = Client()
    login(c, "ami@example.org", capsys)
    monkeypatch.setenv("ALLOWED_EMAILS", "autre@example.org")
    assert c.call("GET", "/api/jobs")[0] == 401


def test_email_mode_anonymous_cookie_is_refused(aws, monkeypatch):
    c = Client()
    c.call("GET", "/api/me")  # cookie anonyme (mode open)
    monkeypatch.setenv("AUTH_MODE", "email")
    assert c.call("GET", "/api/jobs")[0] == 401


def test_email_mode_login_rate_limit(aws, email_mode, capsys):
    c = Client()
    codes = [c.call("POST", "/api/login", {"email": "ami@example.org", "turnstile": "x"})[0] for _ in range(4)]
    assert codes == [204, 204, 204, 429]
