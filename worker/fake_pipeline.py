"""Chaîne factice (P2S_FAKE_PIPELINE=1) : tests de l'API et du worker, dev local sans modèles.
Écrit les fichiers attendus de `p2s` en une seconde : PDF d'une page, MusicXML minimal, MIDI vide."""
import json
import sys
import time
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
time.sleep(float(__import__("os").environ.get("P2S_FAKE_SECONDS", "1")))
if "fail" in src.name:
    sys.exit("échec simulé")
pdf = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
       b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")
(out / "score.pdf").write_bytes(pdf)
(out / "score.musicxml").write_text('<?xml version="1.0"?><score-partwise version="4.0"/>')
(out / "performance.mid").write_bytes(b"MThd\x00\x00\x00\x06\x00\x00\x00\x01\x01\xe0")
# PNG 1×1 blanc
(out / "score-page1.png").write_bytes(bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c63f8ffff3f0005fe02fea7d6a4ea0000000049454e44ae426082"))
(out / "review.json").write_text("[]")
lang = sys.argv[3] if len(sys.argv) > 3 else "fr"
(out / "run.json").write_text(json.dumps({"lang": lang, "steps": {"score": {"backend": "duet"}},
                                          "timings": {"total": 1.0, "audio_duration": 1.0}}))
