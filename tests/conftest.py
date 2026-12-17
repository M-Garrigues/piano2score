"""Tests du service (api/ et worker/) : AWS simulé par moto, chaîne musicale factice (fake_pipeline.py).
La vraie chaîne est testée par worker/smoke.py (image Docker, CI et scripts/deploy.sh)."""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
sys.path.insert(0, str(ROOT / "worker"))

PUBLIC_URL = "https://piano2score.optrail.eu"
os.environ.update({
    "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test", "AWS_REGION": "eu-north-1",
    "AWS_DEFAULT_REGION": "eu-north-1", "TABLE": "piano2score", "DATA_BUCKET": "p2s-data-test",
    "PUBLIC_URL": PUBLIC_URL, "SESSION_SECRET": "s" * 48, "TURNSTILE_SECRET": "dev", "MAIL_MODE": "log",
    "ALLOWED_EMAILS": "ami@example.org, Moi.Meme@gmail.com", "WORKER_FUNCTION": "piano2score-worker",
    "P2S_FAKE_PIPELINE": "1", "P2S_FAKE_SECONDS": "0",
})
os.environ.pop("AUTH_MODE", None)  # défaut : open
os.environ.pop("DEV_FILES_URL", None)

import auth  # noqa: E402

real_verify_turnstile = auth.verify_turnstile
auth.verify_turnstile = lambda token, ip: bool(token) and token != "bad"

NOW = datetime(2027, 1, 10, 12, tzinfo=timezone.utc)


@pytest.fixture
def aws(tmp_path, monkeypatch):
    import boto3
    from moto import mock_aws

    import storage
    import store

    monkeypatch.setenv("P2S_WORK_DIR", str(tmp_path / "jobs"))
    with mock_aws():
        store.reset()
        storage.reset()
        boto3.client("dynamodb").create_table(
            TableName="piano2score", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": a, "AttributeType": "S"} for a in ("pk", "sk")])
        boto3.client("s3").create_bucket(Bucket="p2s-data-test",
                                         CreateBucketConfiguration={"LocationConstraint": "eu-north-1"})
        invoked = []
        monkeypatch.setattr(storage, "invoke_worker", invoked.append)
        yield invoked


class Client:
    """Appelle web.dispatch comme le ferait CloudFront (payload v2 de Function URL), garde le cookie."""

    def __init__(self, now=NOW, ip="203.0.113.7"):
        self.cookies: dict[str, str] = {}
        self.raw_cookies: list[str] = []
        self.now, self.ip = now, ip

    def call(self, method, path, body=None, origin=PUBLIC_URL):
        import routes  # noqa: F401
        import web

        headers = {"cloudfront-viewer-address": f"{self.ip}:4444"}
        if method != "GET":
            headers.update({"content-type": "application/json", "origin": origin})
        event = {"requestContext": {"http": {"method": method, "path": path}}, "rawPath": path,
                 "headers": headers, "cookies": [f"{k}={v}" for k, v in self.cookies.items()],
                 "body": json.dumps(body) if body is not None else ""}
        r = web.dispatch(event, self.now)
        self.raw_cookies = r.get("cookies", [])
        for c in r.get("cookies", []):
            k, _, rest = c.partition("=")
            v = rest.split(";", 1)[0]
            if "Max-Age=0" in c:
                self.cookies.pop(k, None)
            else:
                self.cookies[k] = v
        return r["statusCode"], json.loads(r["body"]) if r.get("body") else None


@pytest.fixture
def email_mode(monkeypatch):
    """Mode email (AUTH_MODE=email) : connexion par lien, liste ALLOWED_EMAILS."""
    monkeypatch.setenv("AUTH_MODE", "email")


def login(client: Client, email: str, capsys) -> None:
    import re

    assert client.call("POST", "/api/login", {"email": email, "turnstile": "x"})[0] == 204
    token = re.search(r"connexion\?t=(\S+)", capsys.readouterr().out).group(1)
    status, body = client.call("POST", "/api/auth", {"t": token})
    assert status == 200, body
