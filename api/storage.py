"""S3 (dépôt et résultats, URL présignées) et déclenchement du worker.

Clés : uploads/<uid>/<id>/source (fichier envoyé, supprimé par le worker ; cycle de vie 1 jour),
results/<uid>/<id>/<fichier> (cycle de vie 2 jours). Rien n'est gardé au-delà.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

UPLOAD_TTL = 900        # s : validité de l'URL de dépôt
DOWNLOAD_TTL = 3600     # s : validité des liens de téléchargement


@lru_cache(maxsize=1)
def s3():
    # Style « virtual host » : l'hôte du bucket est fixe, donc autorisable dans la CSP et le CORS.
    return boto3.client("s3", region_name=os.environ.get("AWS_REGION", "eu-north-1"),
                        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))


def reset() -> None:
    s3.cache_clear()


def bucket() -> str:
    return os.environ["DATA_BUCKET"]


def upload_key(uid: str, jid: str) -> str:
    return f"uploads/{uid}/{jid}/source"


def result_key(uid: str, jid: str, name: str) -> str:
    return f"results/{uid}/{jid}/{name}"


def presign_upload(uid: str, jid: str, max_bytes: int) -> dict:
    """POST présigné : clé imposée, taille bornée (vérifiée par S3)."""
    if os.environ.get("DEV_FILES_URL"):  # scripts/dev_server.py : pas de S3 réel
        return {"url": f"{os.environ['DEV_FILES_URL']}/upload/{uid}/{jid}", "fields": {}}
    return s3().generate_presigned_post(
        bucket(), upload_key(uid, jid), Fields={}, ExpiresIn=UPLOAD_TTL,
        Conditions=[["content-length-range", 1, max_bytes]])


def uploaded_size(uid: str, jid: str) -> int | None:
    try:
        return s3().head_object(Bucket=bucket(), Key=upload_key(uid, jid))["ContentLength"]
    except ClientError as e:
        if e.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
            return None
        raise


def presign_download(uid: str, jid: str, name: str, filename: str, inline: bool = False) -> str:
    if os.environ.get("DEV_FILES_URL"):
        return f"{os.environ['DEV_FILES_URL']}/download/{uid}/{jid}/{name}"
    disp = "inline" if inline else f'attachment; filename="{filename}"'
    return s3().generate_presigned_url("get_object", ExpiresIn=DOWNLOAD_TTL, Params={
        "Bucket": bucket(), "Key": result_key(uid, jid, name), "ResponseContentDisposition": disp})


def delete_job_files(uid: str, jid: str) -> None:
    keys = [upload_key(uid, jid)]
    r = s3().list_objects_v2(Bucket=bucket(), Prefix=f"results/{uid}/{jid}/")
    keys += [o["Key"] for o in r.get("Contents", [])]
    s3().delete_objects(Bucket=bucket(), Delete={"Objects": [{"Key": k} for k in keys], "Quiet": True})


# Remplaçable (tests, serveur de dev qui lance le worker dans un fil).
def _invoke(payload: dict) -> None:
    boto3.client("lambda", region_name=os.environ.get("AWS_REGION", "eu-north-1")).invoke(
        FunctionName=os.environ["WORKER_FUNCTION"], InvocationType="Event", Payload=json.dumps(payload).encode())


invoke_worker = _invoke
