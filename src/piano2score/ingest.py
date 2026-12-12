"""Ingestion : URL (YouTube ou autre, via yt-dlp) ou fichier local -> WAV mono 44,1 kHz."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SAMPLE_RATE = 44100

_URL_RE = re.compile(r"^(https?://|ytsearch\d*:)", re.IGNORECASE)


class IngestError(RuntimeError):
    pass


def is_url(source: str) -> bool:
    return bool(_URL_RE.match(source.strip()))


def _deno_path() -> str | None:
    """Deno installé dans le venv (paquet PyPI `deno`) ou sur le PATH."""
    local = Path(sys.prefix) / "bin" / "deno"
    if local.is_file():
        return str(local)
    return shutil.which("deno")


def download(url: str, work_dir: Path) -> tuple[Path, dict]:
    """Télécharge la meilleure piste audio avec yt-dlp (sans ré-encodage)."""
    try:
        import yt_dlp
    except ImportError as exc:  # pragma: no cover
        raise IngestError("yt-dlp n'est pas installé (pip install 'yt-dlp[default]').") from exc

    work_dir.mkdir(parents=True, exist_ok=True)
    opts = {
        "format": "bestaudio/best",
        "outtmpl": str(work_dir / "source.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": False,
        "overwrites": True,
        "restrictfilenames": True,
    }
    deno = _deno_path()
    if deno:
        opts["js_runtimes"] = {"deno": {"path": deno}}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info and info.get("_type") == "playlist":
                info = (info.get("entries") or [None])[0]
            if not info:
                raise IngestError(f"yt-dlp n'a renvoyé aucune vidéo pour {url!r}")
            path = Path(info.get("requested_downloads", [{}])[0].get("filepath")
                        or ydl.prepare_filename(info))
    except yt_dlp.utils.DownloadError as exc:
        raise IngestError(f"Échec yt-dlp : {exc}") from exc
    if not path.is_file():
        raise IngestError(f"Fichier téléchargé introuvable : {path}")
    meta = {
        "title": info.get("title"),
        "uploader": info.get("uploader"),
        "webpage_url": info.get("webpage_url") or url,
        "duration": info.get("duration"),
        "license": info.get("license"),
        "downloader": f"yt-dlp {yt_dlp.version.__version__}",
        "chapters": info.get("chapters"),
        "description": info.get("description"),
    }
    return path, meta


_YT_RE = re.compile(r"^https?://(www\.|m\.|music\.)?(youtube\.com|youtu\.be)/", re.I)


def is_youtube(url: str | None) -> bool:
    return bool(url) and bool(_YT_RE.match(url.strip()))


def oembed(url: str, timeout: float = 10.0) -> dict | None:
    """Titre et chaîne d'une vidéo YouTube via oEmbed (aucun téléchargement, pas de JS)."""
    import urllib.parse
    import urllib.request

    q = urllib.parse.urlencode({"url": url, "format": "json"})
    req = urllib.request.Request(f"https://www.youtube.com/oembed?{q}",
                                 headers={"User-Agent": "piano2score/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}
    return {"title": data.get("title"), "author_name": data.get("author_name"),
            "author_url": data.get("author_url")}


def fetch_info(url: str) -> dict:
    """Métadonnées yt-dlp sans téléchargement (chapitres, description). Peut échouer (anti-robot)."""
    import yt_dlp

    opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "skip_download": True}
    deno = _deno_path()
    if deno:
        opts["js_runtimes"] = {"deno": {"path": deno}}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False) or {}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {str(exc)[:300]}"}
    return {"title": info.get("title"), "uploader": info.get("uploader"),
            "chapters": info.get("chapters"), "description": info.get("description")}


def to_wav(src: Path, dst: Path) -> None:
    """Décode n'importe quel conteneur audio/vidéo en WAV PCM 16 bits mono 44,1 kHz."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise IngestError("ffmpeg est introuvable sur le PATH.")
    cmd = [
        ffmpeg, "-nostdin", "-hide_banner", "-v", "error", "-y",
        "-i", str(src), "-map", "0:a:0", "-vn",
        "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(dst),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise IngestError(f"ffmpeg a échoué : {res.stderr.strip()}")


def wav_duration(path: Path) -> float:
    import wave

    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def run(source: str, out_dir: Path) -> dict:
    """Produit out_dir/audio.wav ; renvoie des métadonnées (titre, durée…)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    wav = out_dir / "audio.wav"
    if is_url(source):
        tmp = out_dir / "_download"
        src, meta = download(source, tmp)
        meta["source_type"] = "url"
        try:
            to_wav(src, wav)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    else:
        src = Path(source).expanduser()
        if not src.is_file():
            raise IngestError(f"Fichier introuvable : {src}")
        meta = {"title": src.stem, "source_type": "file", "path": str(src.resolve())}
        to_wav(src, wav)
    meta["audio_duration_s"] = round(wav_duration(wav), 3)
    (out_dir / "source.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
                                         encoding="utf-8")
    return meta
