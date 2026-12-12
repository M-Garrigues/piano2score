"""MusicXML -> SVG (Verovio) -> PDF multi-pages (cairosvg + pypdf).

cairosvg ne lit pas les polices WOFF2 embarquées par Verovio en @font-face ; les glyphes
SMuFL placés dans du texte (ex. la noire de l'indication métronomique) sortaient en
« NO GLYPH ». On extrait donc la police Leipzig livrée avec Verovio en OTF, dans un dossier
de cache, et on la déclare à fontconfig via FONTCONFIG_FILE avant le premier rendu cairo.
"""

from __future__ import annotations

import base64
import io
import os
import re
from pathlib import Path

# A4 en dixièmes de mm (unités Verovio) ; scale 40 = taille de portée ~ 7 mm à l'impression.
DEFAULT_OPTIONS = {
    "pageWidth": 2100,
    "pageHeight": 2970,
    "pageMarginTop": 80,
    "pageMarginBottom": 80,
    "pageMarginLeft": 90,
    "pageMarginRight": 90,
    "scale": 40,
    "breaks": "auto",
    "footer": "none",
    "header": "auto",
    "adjustPageHeight": False,
    "font": "Leipzig",
    "spacingSystem": 12,
}

_FONTS_READY = False


def _cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    d = Path(base) / "piano2score" / "fonts"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _prepare_fonts() -> None:
    """Rend la police musicale Leipzig visible par cairo (fontconfig)."""
    global _FONTS_READY
    if _FONTS_READY:
        return
    _FONTS_READY = True
    try:
        import verovio
        from fontTools.ttLib import TTFont

        cache = _cache_dir()
        otf = cache / "Leipzig.otf"
        if not otf.exists():
            css = Path(verovio.__file__).parent / "data" / "Leipzig.css"
            m = re.search(r"base64,([A-Za-z0-9+/=]+)", css.read_text(encoding="utf-8"))
            font = TTFont(io.BytesIO(base64.b64decode(m.group(1))))
            font.flavor = None
            font.save(str(otf))
        conf = cache / "fonts.conf"
        conf.write_text(
            '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
            '  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>\n'
            f"  <dir>{cache}</dir>\n  <cachedir>{cache / 'fc-cache'}</cachedir>\n"
            "</fontconfig>\n", encoding="utf-8")
        os.environ.setdefault("FONTCONFIG_FILE", str(conf))
    except Exception as exc:  # noqa: BLE001 - dégradation acceptable (glyphe texte manquant)
        print(f"[engrave] police Leipzig non installée pour cairo : {exc}")


def render_svgs(musicxml: Path, options: dict | None = None) -> list[str]:
    import verovio

    tk = verovio.toolkit()
    verovio.enableLog(verovio.LOG_ERROR) if hasattr(verovio, "enableLog") else None
    opts = dict(DEFAULT_OPTIONS)
    opts.update(options or {})
    tk.setOptions(opts)
    if not tk.loadFile(str(musicxml)):
        raise RuntimeError(f"Verovio n'a pas pu charger {musicxml}")
    return [tk.renderToSVG(i) for i in range(1, tk.getPageCount() + 1)]


def run(musicxml: Path, out_dir: Path, preview_png: bool = True,
        keep_svg: bool = False) -> dict:
    _prepare_fonts()
    import cairosvg
    from pypdf import PdfReader, PdfWriter

    svgs = render_svgs(musicxml)
    writer = PdfWriter()
    for i, svg in enumerate(svgs, 1):
        data = svg.encode("utf-8")
        if keep_svg:
            (out_dir / f"score-{i}.svg").write_bytes(data)
        pdf_bytes = cairosvg.svg2pdf(bytestring=data)
        for page in PdfReader(io.BytesIO(pdf_bytes)).pages:
            writer.add_page(page)
        if preview_png and i == 1:
            cairosvg.svg2png(bytestring=data, write_to=str(out_dir / "score-page1.png"),
                             output_width=1240, background_color="white")
    with open(out_dir / "score.pdf", "wb") as fh:
        writer.write(fh)
    return {"pages": len(svgs), "engraver": "verovio", "pdf": "cairosvg+pypdf"}
