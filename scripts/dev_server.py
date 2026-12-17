"""Serveur local : l'API de la Lambda sur http://localhost:8787, AWS simulé par moto (en mémoire),
worker lancé dans un fil. Aucun accès AWS.

    python scripts/dev_server.py [--real] [--email [--allow a@b.fr,c@d.fr]]

Par défaut, mode open (AUTH_MODE=open) : pas de connexion, identité anonyme par cookie.
--email : mode e-mail ; saisir une adresse autorisée (défaut dev@example.org), le lien s'affiche ici.
Sans --real : chaîne factice (worker/fake_pipeline.py, 8 s) ; avec --real : vraie chaîne `p2s` du
.venv de la racine (modèles ONNX dans data/models/onnx). Dépôt et téléchargements passent par
/api/_dev/* (au lieu des URL S3 présignées).
"""
from __future__ import annotations

import argparse
import email
import email.policy
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote_plus

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "api"), str(ROOT / "worker")]
os.environ.update({
    "AWS_ACCESS_KEY_ID": "dev", "AWS_SECRET_ACCESS_KEY": "dev", "AWS_DEFAULT_REGION": "eu-north-1",
    "AWS_REGION": "eu-north-1", "TABLE": "piano2score", "DATA_BUCKET": "piano2score-data-dev",
    "PUBLIC_URL": os.environ.get("PUBLIC_URL", "http://localhost:5173"), "SESSION_SECRET": "d" * 48,
    "TURNSTILE_SECRET": "dev", "MAIL_MODE": "log", "WORKER_FUNCTION": "piano2score-worker",
    "DEV_FILES_URL": "/api/_dev", "P2S_WORK_DIR": str(ROOT / "out" / "dev-jobs"),
})

from moto import mock_aws  # noqa: E402


def s3():
    import boto3

    return boto3.client("s3")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes = b"", headers: dict | None = None, cookies=()):
        self.send_response(status)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        for c in cookies:
            self.send_header("Set-Cookie", c)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _dev_files(self, path: str, raw: bytes) -> None:
        import storage

        parts = path.split("/")[3:]  # /api/_dev/<upload|download>/<uid>/<jid>[/<nom>]
        if parts[0] == "upload" and self.command == "POST" and len(parts) == 3:
            msg = email.message_from_bytes(b"Content-Type: " + self.headers["content-type"].encode() + b"\r\n\r\n" + raw,
                                           policy=email.policy.default)
            data = next(p.get_payload(decode=True) for p in msg.iter_parts() if p.get_filename())
            s3().put_object(Bucket=storage.bucket(), Key=storage.upload_key(parts[1], parts[2]), Body=data)
            return self._send(204)
        if parts[0] == "download" and len(parts) == 4:
            obj = s3().get_object(Bucket=storage.bucket(), Key=storage.result_key(*parts[1:]))
            ctype = {"pdf": "application/pdf", "png": "image/png", "mid": "audio/midi"}.get(
                parts[3].rsplit(".", 1)[-1], "application/octet-stream")
            return self._send(200, obj["Body"].read(), {"content-type": ctype})
        self._send(404)

    def _go(self):
        import web

        path, _, qs = self.path.partition("?")
        length = int(self.headers.get("content-length") or 0)
        raw = self.rfile.read(length) if length else b""
        if path.startswith("/api/_dev/"):
            return self._dev_files(path, raw)
        headers = {k.lower(): v for k, v in self.headers.items() if k.lower() != "cookie"}
        headers["cloudfront-viewer-address"] = f"{self.client_address[0]}:{self.client_address[1]}"
        query = dict(p.split("=", 1) if "=" in p else (p, "") for p in qs.split("&") if p)
        event = {
            "requestContext": {"http": {"method": self.command, "path": path}}, "rawPath": path,
            "headers": headers, "queryStringParameters": {k: unquote_plus(v) for k, v in query.items()},
            "cookies": [c.strip() for c in (self.headers.get("cookie") or "").split(";") if c.strip()],
            "body": raw.decode(), "isBase64Encoded": False,
        }
        res = web.dispatch(event)
        self._send(res["statusCode"], res.get("body", "").encode(), res.get("headers"), res.get("cookies", []))

    do_GET = do_POST = do_DELETE = _go

    def log_message(self, *a):  # web.dispatch journalise déjà
        pass


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8787)
    p.add_argument("--email", action="store_true", help="mode e-mail (lien de connexion) au lieu du mode open")
    p.add_argument("--allow", default="dev@example.org", help="mode e-mail : adresses autorisées, séparées par des virgules")
    p.add_argument("--real", action="store_true", help="vraie chaîne p2s (sinon factice)")
    a = p.parse_args()
    os.environ["AUTH_MODE"] = "email" if a.email else "open"
    os.environ["ALLOWED_EMAILS"] = a.allow
    if a.real:
        os.environ["P2S_PYTHON"] = str(ROOT / ".venv" / "bin" / "python")
    else:
        os.environ.update(P2S_FAKE_PIPELINE="1", P2S_FAKE_SECONDS=os.environ.get("P2S_FAKE_SECONDS", "8"))
    with mock_aws():
        import boto3

        import worker
        import routes  # noqa: F401  (enregistre les routes)
        import storage

        boto3.client("dynamodb").create_table(
            TableName="piano2score", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k in ("pk", "sk")])
        s3().create_bucket(Bucket="piano2score-data-dev", CreateBucketConfiguration={"LocationConstraint": "eu-north-1"})
        # Invocation asynchrone du worker → fil local, même code que la Lambda.
        storage.invoke_worker = lambda ev: threading.Thread(
            target=worker.process, args=(ev["uid"], ev["job"], 900), daemon=True).start()
        print(json.dumps({"msg": "dev", "url": f"http://localhost:{a.port}", "mode": os.environ["AUTH_MODE"],
                          "pipeline": "réelle" if a.real else "factice"}), flush=True)
        ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
