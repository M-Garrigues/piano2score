"""Lambda piano2score-worker (image conteneur) : une tâche = un fichier audio/vidéo → partition.

Invoquée en asynchrone par l'API ({"uid", "job"}) une fois le fichier déposé sur S3. Étapes :
statut queued → running (conditionnel : un événement rejoué ne relance rien), téléchargement dans
/tmp, durée vérifiée par ffprobe, chaîne `p2s` dans un sous-processus (délai = temps Lambda restant
moins une marge, pour écrire l'échec avant d'être tué), envoi des résultats sur S3, suppression du
fichier source, statut done | failed. Aucune exception ne remonte : l'échec est écrit dans la tâche
et journalisé (`job_failed` → alarme) ; la Lambda n'est jamais relancée (maximum_retry_attempts = 0).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

RESULTS = {"pdf": "score.pdf", "musicxml": "score.musicxml", "midi": "performance.mid", "preview": "score-page1.png"}
MARGIN_S = 45            # écrire l'échec et nettoyer avant la fin du délai Lambda
WORK = Path(os.environ.get("P2S_WORK_DIR", "/tmp/jobs"))


def log(msg: str, **kw) -> None:
    print(json.dumps({"msg": msg, **kw}, ensure_ascii=False, default=str), flush=True)


def _aws():
    import boto3

    region = os.environ.get("AWS_REGION", "eu-north-1")
    return (boto3.resource("dynamodb", region_name=region).Table(os.environ["TABLE"]),
            boto3.client("s3", region_name=region))


def _update(table, uid: str, jid: str, status: str, expect: str, **fields) -> bool:
    from botocore.exceptions import ClientError

    names = {"#s": "status", **{f"#f{i}": k for i, k in enumerate(fields)}}
    values = {":s": status, ":e": expect, **{f":v{i}": v for i, v in enumerate(fields.values())}}
    sets = ", ".join(["#s = :s"] + [f"#f{i} = :v{i}" for i in range(len(fields))])
    try:
        table.update_item(Key={"pk": f"USER#{uid}", "sk": f"JOB#{jid}"}, UpdateExpression=f"SET {sets}",
                          ConditionExpression="#s = :e", ExpressionAttributeNames=names,
                          ExpressionAttributeValues=values)
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def safe_stem(name: str) -> str:
    """Nom de fichier local lisible (la chaîne en tire le titre par défaut), sans surprise pour ffmpeg."""
    s = unicodedata.normalize("NFKD", os.path.splitext(re.sub(r"[/\\]", " ", name))[0])
    s = re.sub(r"[^A-Za-z0-9 _-]+", " ", "".join(c for c in s if not unicodedata.combining(c)))
    return re.sub(r"\s+", " ", s).strip()[:80] or "enregistrement"


def probe_duration(path: Path) -> float | None:
    """Durée (s) du flux audio d'après ffprobe ; None si illisible ou sans audio."""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                              "format=duration:stream=codec_type", "-of", "json", str(path)],
                             capture_output=True, text=True, timeout=60, check=True).stdout
        info = json.loads(out)
        if not info.get("streams"):
            return None
        return float(info["format"]["duration"])
    except (subprocess.SubprocessError, ValueError, KeyError, OSError):
        return None


def run_pipeline(src: Path, out: Path, title: str, composer: str, timeout: float, lang: str = "fr") -> dict:
    """Chaîne complète dans un sous-processus (délai dur, mémoire rendue à la fin). Lève en cas d'échec."""
    python = os.environ.get("P2S_PYTHON", sys.executable)  # dev local : le .venv de la chaîne
    cmd = [python, "-m", "piano2score.cli", str(src), "-o", str(out)]
    if title:
        cmd += ["--title", title]
    if composer:
        cmd += ["--composer", composer]
    cmd += ["--lang", lang if lang in ("fr", "en") else "fr"]  # pied de page, sommaire
    if os.environ.get("P2S_FAKE_PIPELINE"):  # tests et dev sans modèles : partition factice
        cmd = [sys.executable, str(Path(__file__).with_name("fake_pipeline.py")), str(src), str(out), cmd[-1]]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"p2s code {r.returncode} : {r.stderr[-2000:]}")
    return json.loads((out / "run.json").read_text()) if (out / "run.json").exists() else {}


def warnings_of(run: dict, out: Path) -> list[str]:
    w = []
    score = (run.get("steps") or {}).get("score") or {}
    if score.get("backend") and score.get("backend") != "duet":
        w.append("fallback")  # repli music21 : partition rythmiquement grossière
    try:
        if json.loads((out / "review.json").read_text()):
            w.append("review")  # passages incertains signalés par DuET ou la règle de mesure
    except (OSError, ValueError):
        pass
    return w


def process(uid: str, jid: str, remaining_s: float, aws=None) -> str:
    table, s3 = aws or _aws()
    bucket = os.environ["DATA_BUCKET"]
    now = int(time.time())
    if not _update(table, uid, jid, "running", "queued", started=now):
        log("job_skipped", job=jid)  # événement rejoué ou tâche supprimée
        return "skipped"
    job = table.get_item(Key={"pk": f"USER#{uid}", "sk": f"JOB#{jid}"})["Item"]
    work = WORK / jid
    shutil.rmtree(work, ignore_errors=True)
    out = work / "out"
    out.mkdir(parents=True)
    src = work / f"{safe_stem(job.get('filename', ''))}.{job.get('ext', 'bin')}"
    upload_key = f"uploads/{uid}/{jid}/source"
    t0 = time.monotonic()
    status, fields = "failed", {}
    try:
        s3.download_file(bucket, upload_key, str(src))
        duration = probe_duration(src)
        max_s = float(os.environ.get("MAX_SECONDS", 600))
        if duration is None:
            fields = {"error": "unreadable"}
        elif duration > max_s + 1:
            fields = {"error": "too_long", "duration": _dec(round(duration, 1))}
        else:
            table.update_item(Key={"pk": f"USER#{uid}", "sk": f"JOB#{jid}"},
                              UpdateExpression="SET #d = :d", ExpressionAttributeNames={"#d": "duration"},
                              ExpressionAttributeValues={":d": _dec(round(duration, 1))})
            budget = remaining_s - MARGIN_S - (time.monotonic() - t0)
            run = run_pipeline(src, out, job.get("title", ""), job.get("composer", ""), budget,
                               job.get("lang", "fr"))
            files = {}
            for kind, name in RESULTS.items():
                if (out / name).exists():
                    s3.upload_file(str(out / name), bucket, f"results/{uid}/{jid}/{name}")
                    files[kind] = name
            if "pdf" not in files:
                raise RuntimeError("score.pdf absent")
            timings = {k: _dec(round(v, 1)) for k, v in (run.get("timings") or {}).items()
                       if isinstance(v, (int, float))}
            status = "done"
            fields = {"files": files, "warnings": warnings_of(run, out), "timings": timings}
    except subprocess.TimeoutExpired:
        fields = {"error": "timeout"}
    except Exception as e:  # noqa: BLE001
        log("job_error", job=jid, error=f"{type(e).__name__}: {str(e)[-1500:]}")
        fields = {"error": "internal"}
    finally:
        shutil.rmtree(work, ignore_errors=True)
        try:
            s3.delete_object(Bucket=bucket, Key=upload_key)  # on ne garde pas l'enregistrement
        except Exception:  # noqa: BLE001  (cycle de vie S3 d'un jour en filet)
            pass
    fields["finished"] = int(time.time())
    _update(table, uid, jid, status, "running", **fields)
    elapsed = round(time.monotonic() - t0, 1)
    if status == "done":
        log("job_done", job=jid, seconds=elapsed, audio=job.get("duration"))
    else:
        log("job_failed", job=jid, seconds=elapsed, error=fields.get("error"))
    return status


def _dec(x: float):
    from decimal import Decimal

    return Decimal(str(x))


def lambda_handler(event: dict, context=None) -> dict:
    if event.get("smoke"):  # scripts/deploy.sh : la vraie chaîne sur Lambda, extrait synthétique, sans AWS
        import smoke

        return smoke.run()
    remaining = context.get_remaining_time_in_millis() / 1000 if context else 900
    return {"status": process(event["uid"], event["job"], remaining)}
