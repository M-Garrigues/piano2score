"""Langue des textes imprimés sur la partition (pied de page, sommaire) : défaut fr, en sur demande."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from piano2score import engrave, polish  # noqa: E402

SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="840px" height="1188px"></svg>'


def test_footer_default_fr_and_en():
    assert "Transcription automatique piano2score" in engrave.decorate_all([SVG])[0]
    assert "Automatic transcription by piano2score" in engrave.decorate_all([SVG], lang="en")[0]


def test_title_page_and_credits_follow_lang():
    toc = [{"n": 1, "title": "a", "page": 2}]
    en = engrave.title_page_svg(polish.Metadata(title="X", performer="Y", source_url="u", lang="en"), toc)
    assert "Contents" in en and "Performed by Y" in en and "Source: u" in en
    fr = engrave.title_page_svg(polish.Metadata(title="X", performer="Y"), toc)
    assert "Sommaire" in fr and "Interprétation : Y" in fr
