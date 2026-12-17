from datetime import timedelta

import boto3
from conftest import NOW, Client

import worker


def _queued_job(c, capsys, filename="Prélude.mp3", **kw):
    body = {"filename": filename, "size": 10, "title": "Prélude", "turnstile": "x", **kw}
    out = c.call("POST", "/api/jobs", body)[1]
    jid = out["job"]["id"]
    boto3.client("s3").put_object(Bucket="p2s-data-test", Key=out["upload"]["fields"]["key"], Body=b"0123456789")
    c.call("POST", f"/api/jobs/{jid}/start", {})
    return out["upload"]["fields"]["key"].split("/")[1], jid  # uploads/<uid>/<jid>/source


def _aws():
    return boto3.resource("dynamodb").Table("piano2score"), boto3.client("s3")


def _keys():
    return sorted(o["Key"].rsplit("/", 1)[-1] for o in
                  boto3.client("s3").list_objects_v2(Bucket="p2s-data-test").get("Contents", []))


def test_worker_done_then_download_and_delete(aws, capsys, monkeypatch):
    monkeypatch.setattr(worker, "probe_duration", lambda p: 95.0)
    c = Client()
    uid, jid = _queued_job(c, capsys)
    assert worker.process(uid, jid, 900, _aws()) == "done"
    assert worker.process(uid, jid, 900, _aws()) == "skipped"  # événement rejoué
    assert _keys() == ["performance.mid", "score-page1.png", "score.musicxml", "score.pdf"]  # source supprimée
    later = Client(NOW + timedelta(minutes=5))
    later.cookies = c.cookies
    j = later.call("GET", f"/api/jobs/{jid}")[1]
    assert j["status"] == "done" and j["duration"] == 95.0 and j["warnings"] == []
    assert set(j["files"]) == {"pdf", "musicxml", "midi", "preview"}
    assert "Prelude.pdf" in j["files"]["pdf"] and "inline" in j["files"]["preview"]
    assert later.call("GET", "/api/jobs")[1]["jobs"][0]["id"] == jid
    assert later.call("DELETE", f"/api/jobs/{jid}", {})[0] == 204
    assert _keys() == [] and later.call("GET", f"/api/jobs/{jid}")[0] == 404


def test_worker_rejects_long_and_unreadable(aws, capsys, monkeypatch):
    c = Client()
    monkeypatch.setattr(worker, "probe_duration", lambda p: 700.0)
    uid, jid = _queued_job(c, capsys)
    assert worker.process(uid, jid, 900, _aws()) == "failed"
    j = c.call("GET", f"/api/jobs/{jid}")[1]
    assert (j["status"], j["error"], j["duration"]) == ("failed", "too_long", 700.0)
    assert _keys() == []
    monkeypatch.setattr(worker, "probe_duration", lambda p: None)
    uid, jid = _queued_job(c, capsys)
    worker.process(uid, jid, 900, _aws())
    assert c.call("GET", f"/api/jobs/{jid}")[1]["error"] == "unreadable"


def test_worker_pipeline_failure_is_recorded(aws, capsys, monkeypatch):
    monkeypatch.setattr(worker, "probe_duration", lambda p: 30.0)
    c = Client()
    uid, jid = _queued_job(c, capsys, filename="fail.wav")
    assert worker.process(uid, jid, 900, _aws()) == "failed"
    assert "job_failed" in capsys.readouterr().out
    assert c.call("GET", f"/api/jobs/{jid}")[1]["error"] == "internal"
    assert _keys() == []


def test_safe_stem():
    assert worker.safe_stem("Chopin – Nocturne op.9/2 (live).mp4") == "Chopin Nocturne op 9 2 live"
    assert worker.safe_stem("../../") == "enregistrement"


def test_worker_passes_lang_to_pipeline(aws, capsys, monkeypatch):
    monkeypatch.setattr(worker, "probe_duration", lambda p: 95.0)
    seen = []
    real = worker.run_pipeline
    monkeypatch.setattr(worker, "run_pipeline", lambda *a, **k: seen.append(a[5:] or k) or real(*a, **k))
    c = Client()
    for lang in ("en", None):
        uid, jid = _queued_job(c, capsys, **({"lang": lang} if lang else {}))
        assert worker.process(uid, jid, 900, _aws()) == "done"
    assert seen == [("en",), ("fr",)]


def test_pipeline_command_carries_lang(monkeypatch, tmp_path):
    calls = []

    class R:
        returncode = 0

    monkeypatch.delenv("P2S_FAKE_PIPELINE", raising=False)
    monkeypatch.setattr(worker.subprocess, "run", lambda cmd, **k: calls.append(cmd) or R())
    worker.run_pipeline(tmp_path / "a.mp3", tmp_path, "T", "", 10, "en")
    worker.run_pipeline(tmp_path / "a.mp3", tmp_path, "T", "", 10, "xx")
    assert calls[0][-2:] == ["--lang", "en"] and calls[1][-2:] == ["--lang", "fr"]
