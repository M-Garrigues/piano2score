import re
from datetime import timedelta

import boto3
from conftest import NOW, Client, login

import auth


def test_login_refuses_unknown_email_silently(aws, capsys):
    c = Client()
    assert c.call("POST", "/api/login", {"email": "inconnu@example.org", "turnstile": "x"})[0] == 204
    assert "connexion?t=" not in capsys.readouterr().out
    assert c.call("GET", "/api/me")[0] == 401


def test_login_flow_and_normalized_allowlist(aws, capsys):
    c = Client()
    login(c, "moimeme+p2s@gmail.com", capsys)  # Moi.Meme@gmail.com autorisé : points et +tag ignorés
    status, me = c.call("GET", "/api/me")
    assert status == 200 and me["email"] == "moimeme+p2s@gmail.com"
    assert me["limits"]["max_seconds"] == 600 and me["jobs_today"] == 0
    assert c.call("POST", "/api/logout", {})[0] == 204
    assert c.call("GET", "/api/me")[0] == 401


def test_token_is_single_use_and_expires(aws, capsys):
    c = Client()
    c.call("POST", "/api/login", {"email": "ami@example.org", "turnstile": "x"})
    token = re.search(r"connexion\?t=(\S+)", capsys.readouterr().out).group(1)
    late = Client(NOW + timedelta(minutes=16))
    assert late.call("POST", "/api/auth", {"t": token})[1] == {"error": "invalid_input", "field": "t"}
    c.call("POST", "/api/login", {"email": "ami@example.org", "turnstile": "x"})
    token = re.search(r"connexion\?t=(\S+)", capsys.readouterr().out).group(1)
    assert c.call("POST", "/api/auth", {"t": token})[0] == 200
    assert Client().call("POST", "/api/auth", {"t": token})[0] == 422


def test_removed_from_allowlist_loses_session(aws, capsys, monkeypatch):
    c = Client()
    login(c, "ami@example.org", capsys)
    monkeypatch.setenv("ALLOWED_EMAILS", "autre@example.org")
    assert c.call("GET", "/api/jobs")[0] == 401


def test_csrf_and_rate_limit(aws, capsys):
    c = Client()
    assert c.call("POST", "/api/login", {"email": "ami@example.org"}, origin="https://evil.example")[0] == 403
    codes = [c.call("POST", "/api/login", {"email": "ami@example.org", "turnstile": "x"})[0] for _ in range(4)]
    assert codes == [204, 204, 204, 429]


def test_real_turnstile_refuses_dev_secret_on_public_domain():
    from conftest import real_verify_turnstile

    assert real_verify_turnstile("x", "1.2.3.4") is False


def _new_job(c, **kw):
    body = {"filename": "Prélude.mp3", "size": 1000, "duration": 95.5, "title": "Prélude", **kw}
    return c.call("POST", "/api/jobs", body)


def test_job_validation(aws, capsys):
    c = Client()
    login(c, "ami@example.org", capsys)
    assert _new_job(c, filename="x.exe")[1] == {"error": "invalid_input", "field": "filename"}
    assert _new_job(c, size=400 * 2**20)[1]["error"] == "too_large"
    assert _new_job(c, duration=601.5)[1]["error"] == "too_long"
    assert _new_job(c, title="x" * 121)[1] == {"error": "invalid_input", "field": "title"}
    assert _new_job(c, size=True)[0] == 422


def test_daily_quota_and_global_cap(aws, capsys, monkeypatch):
    c = Client()
    login(c, "ami@example.org", capsys)
    assert [_new_job(c)[0] for _ in range(6)] == [201] * 5 + [429]
    assert c.call("GET", "/api/me")[1]["jobs_today"] == 5
    monkeypatch.setenv("JOBS_PER_DAY_ALL", "5")
    other = Client()
    login(other, "moi.meme@gmail.com", capsys)
    assert _new_job(other)[1] == {"error": "service_busy"}
    assert other.call("GET", "/api/me")[1]["jobs_today"] == 0  # unité rendue


def test_upload_start_and_isolation(aws, capsys):
    c = Client()
    login(c, "ami@example.org", capsys)
    status, out = _new_job(c)
    assert status == 201
    job, up = out["job"], out["upload"]
    assert job["status"] == "awaiting_upload" and re.fullmatch(r"[0-9a-f]{19}", job["id"])
    uid = auth.uid_of("ami@example.org")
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
    login(other, "moi.meme@gmail.com", capsys)
    assert other.call("GET", f"/api/jobs/{job['id']}")[0] == 404
    assert other.call("GET", "/api/jobs")[1] == {"jobs": []}
    assert c.call("DELETE", f"/api/jobs/{job['id']}", {})[1] == {"error": "job_running"}


def test_lost_jobs_are_reported(aws, capsys):
    import store

    c = Client()
    login(c, "ami@example.org", capsys)
    jid = _new_job(c)[1]["job"]["id"]
    uid = auth.uid_of("ami@example.org")
    later = Client(NOW + timedelta(minutes=21))
    later.cookies = c.cookies
    assert later.call("GET", f"/api/jobs/{jid}")[1]["error"] == "upload_missing"
    store.set_status(uid, jid, "running", "awaiting_upload", started=int(NOW.timestamp()))
    j = later.call("GET", f"/api/jobs/{jid}")[1]
    assert (j["status"], j["error"]) == ("failed", "timeout")
    assert store.get_job(uid, jid)["status"] == "failed"
