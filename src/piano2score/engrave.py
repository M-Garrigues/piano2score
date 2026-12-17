"""MusicXML -> SVG (Verovio) -> PDF multi-pages (cairosvg + pypdf).

- Mise en page A4, police SMuFL Leipzig, sauts de système lus dans le MusicXML (règle
  `breaks` de polish.py, option Verovio `breaks: line`) ; sinon sauts automatiques.
- Pied de page ajouté à chaque page SVG : « Transcription automatique piano2score » (ou en
  anglais avec lang="en") et « page n / N » ; le numéro de page que Verovio place en en-tête est retiré.
- Livre à chapitres : page de titre avec table des matières, puis chaque chapitre sur une
  nouvelle page avec son propre titre.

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
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

from .polish import FOOTER_TEXT, Metadata, text as tr

# A4 en dixièmes de mm (unités Verovio) ; scale 40 = portée d'environ 6,4 mm à l'impression.
DEFAULT_OPTIONS = {
    "pageWidth": 2100,
    "pageHeight": 2970,
    "pageMarginTop": 90,
    "pageMarginBottom": 140,        # place pour le pied de page
    "pageMarginLeft": 100,
    "pageMarginRight": 100,
    "scale": 40,
    "breaks": "auto",
    "footer": "none",
    "header": "auto",
    "adjustPageHeight": False,
    "font": "Leipzig",
    "spacingSystem": 12,
    "spacingStaff": 12,
    "justifyVertically": True,
    "minLastJustification": 0.5,
    "breaksNoWidow": True,
}

TEXT_FONT = "Liberation Serif"
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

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


def _has_encoded_breaks(musicxml: Path) -> bool:
    return 'new-system="yes"' in musicxml.read_text(encoding="utf-8")


def render_svgs(musicxml: Path, options: dict | None = None) -> list[str]:
    import verovio

    if hasattr(verovio, "enableLog"):
        verovio.enableLog(False)
    tk = verovio.toolkit()
    opts = dict(DEFAULT_OPTIONS)
    if _has_encoded_breaks(musicxml):
        opts["breaks"] = "line"     # systèmes imposés, pages calculées par Verovio
    opts.update(options or {})
    tk.setOptions(opts)
    if not tk.loadFile(str(musicxml)):
        raise RuntimeError(f"Verovio n'a pas pu charger {musicxml}")
    return [tk.renderToSVG(i) for i in range(1, tk.getPageCount() + 1)]


def _px(v: str) -> float:
    return float(re.sub(r"[^0-9.]", "", v))


def _style_title(root: ET.Element) -> None:
    """Titre plus grand et gras, sous-titre en italique (Verovio les écrit tous en corps égal)."""
    for g in root.iter(f"{{{SVG_NS}}}g"):
        if "pgHead" not in (g.get("class") or ""):
            continue
        centered = 0
        for text in g.findall(f"{{{SVG_NS}}}text"):
            rend = text.find(f"{{{SVG_NS}}}tspan")
            if rend is None or rend.get("text-anchor") != "middle":
                continue
            centered += 1
            for ts in text.iter(f"{{{SVG_NS}}}tspan"):
                fs = ts.get("font-size")
                if fs and fs.endswith("px") and float(fs[:-2]) > 0:
                    k = 1.8 if centered == 1 else 1.05
                    ts.set("font-size", f"{float(fs[:-2]) * k:.0f}px")
            if centered == 1:
                text.set("font-weight", "bold")
            else:
                text.set("font-style", "italic")
                if rend.get("y"):
                    rend.set("y", str(int(float(rend.get("y")) + 140)))
        break


def decorate(svg: str, page_no: int, total: int, *, keep_header: bool,
             footer: str = FOOTER_TEXT) -> str:
    """Retire l'en-tête automatique (n° de page) hors 1re page et ajoute le pied de page."""
    root = ET.fromstring(svg)
    if not keep_header:
        for parent in root.iter():
            for child in list(parent):
                if "pgHead" in (child.get("class") or ""):
                    parent.remove(child)
    else:
        _style_title(root)
    w, h = _px(root.get("width")), _px(root.get("height"))
    size = w / 95
    y = h - 0.035 * h
    style = {"font-family": TEXT_FONT, "font-size": f"{size:.1f}px", "fill": "#555555"}
    t1 = ET.SubElement(root, f"{{{SVG_NS}}}text", {"x": f"{0.05 * w:.1f}", "y": f"{y:.1f}",
                                                   **style, "font-style": "italic"})
    t1.text = footer
    t2 = ET.SubElement(root, f"{{{SVG_NS}}}text", {"x": f"{0.95 * w:.1f}", "y": f"{y:.1f}",
                                                   "text-anchor": "end", **style})
    t2.text = f"{page_no} / {total}"
    return ET.tostring(root, encoding="unicode")


A4_PT = (595.276, 841.89)


def svgs_to_pdf(svgs: list[str], pdf_path: Path) -> None:
    _prepare_fonts()
    import cairosvg
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter()
    for svg in svgs:
        pdf_bytes = cairosvg.svg2pdf(bytestring=svg.encode("utf-8"))
        for page in PdfReader(io.BytesIO(pdf_bytes)).pages:
            # cairosvg rend la page en 630 x 891 pt (px Verovio à 96 dpi) : 6 % plus grande
            # que l'A4, d'où des notes coupées en bas à l'impression « taille réelle ».
            # On ramène chaque page exactement à l'A4 (595,28 x 841,89 pt).
            writer.add_page(page).scale_to(A4_PT[0], A4_PT[1])
    with open(pdf_path, "wb") as fh:
        writer.write(fh)


def svg_to_png(svg: str, png_path: Path, width: int = 1240) -> None:
    _prepare_fonts()
    import cairosvg

    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(png_path),
                     output_width=width, background_color="white")


def decorate_all(raw: list[str], first_page: int = 1, total: int | None = None,
                 lang: str = "fr") -> list[str]:
    total = total or (first_page - 1 + len(raw))
    return [decorate(s, first_page + i, total, keep_header=(i == 0), footer=tr(lang, "footer"))
            for i, s in enumerate(raw)]


def run(musicxml: Path, out_dir: Path, preview_png: bool = True, keep_svg: bool = False,
        pdf_name: str = "score.pdf", png_name: str = "score-page1.png", lang: str = "fr") -> dict:
    _prepare_fonts()
    raw = render_svgs(musicxml)
    svgs = decorate_all(raw, lang=lang)
    if keep_svg:
        for i, s in enumerate(svgs, 1):
            (out_dir / f"score-{i}.svg").write_text(s, encoding="utf-8")
    svgs_to_pdf(svgs, out_dir / pdf_name)
    if preview_png and svgs:
        svg_to_png(svgs[0], out_dir / png_name)
    return {"pages": len(svgs), "engraver": "verovio", "pdf": "cairosvg+pypdf", "raw_svgs": raw}


# --------------------------------------------------------------------- page de titre / livre
def title_page_svg(meta: Metadata, toc: list[dict], page_no: int = 1, total: int = 1) -> str:
    """Page de titre A4 (840 x 1188 px, comme Verovio) avec table des matières.

    toc : [{"n": 1, "title": "...", "composer": "...", "page": 3, "start": "0:00"}, ...]
    """
    W, H = 840, 1188
    out = [f'<svg xmlns="{SVG_NS}" width="{W}px" height="{H}px" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="white"/>']

    def text(x, y, s, size, anchor="start", weight="normal", style="normal", fill="#000"):
        out.append(f'<text x="{x}" y="{y}" font-family="{TEXT_FONT}" font-size="{size}px" '
                   f'text-anchor="{anchor}" font-weight="{weight}" font-style="{style}" '
                   f'fill="{fill}">{escape(s)}</text>')

    y = 230
    text(W / 2, y, meta.title, 34, "middle", "bold")
    if meta.subtitle:
        y += 42
        text(W / 2, y, meta.subtitle, 17, "middle", style="italic")
    y += 40
    if meta.left_credit():
        text(W / 2, y, meta.left_credit(), 15, "middle")
        y += 26
    if meta.composer:
        text(W / 2, y, meta.composer, 15, "middle")
        y += 26
    y += 50
    text(90, y, tr(meta.lang, "toc"), 19, weight="bold")
    out.append(f'<line x1="90" y1="{y + 10}" x2="{W - 90}" y2="{y + 10}" stroke="#000" '
               'stroke-width="0.8"/>')
    y += 44
    size = 14 if len(toc) <= 14 else 12
    step = 2.4 * size if len(toc) <= 14 else 2.1 * size
    for e in toc:
        left = f"{e['n']}. {e['title']}"
        text(90, y, left, size)
        if e.get("composer"):
            text(110, y + size * 1.05, e["composer"], size * 0.8, style="italic", fill="#444")
        text(W - 90, y, str(e["page"]), size, "end")
        # points de conduite
        approx = 90 + 0.5 * size * len(left) + 10
        out.append(f'<line x1="{approx:.0f}" y1="{y - 3}" x2="{W - 90 - 8 * len(str(e["page"])) - 8}" '
                   f'y2="{y - 3}" stroke="#999" stroke-width="1" stroke-dasharray="1,4"/>')
        y += step
    if meta.source_url:
        text(W / 2, H - 110, tr(meta.lang, "source").format(meta.source_url), 10, "middle", fill="#555")
    out.append("</svg>")
    return decorate("\n".join(out), page_no, total, keep_header=True, footer=tr(meta.lang, "footer"))


def build_book(meta: Metadata, chapters: list[dict], pdf_path: Path,
               preview_dir: Path | None = None) -> dict:
    """chapters : [{"title", "composer", "raw_svgs", "start"}] -> PDF combiné."""
    total = 1 + sum(len(c["raw_svgs"]) for c in chapters)
    toc, page = [], 2
    for i, c in enumerate(chapters, 1):
        toc.append({"n": i, "title": c["title"], "composer": c.get("composer"), "page": page,
                    "start": c.get("start")})
        page += len(c["raw_svgs"])
    svgs = [title_page_svg(meta, toc, 1, total)]
    page = 2
    for c in chapters:
        svgs += decorate_all(c["raw_svgs"], first_page=page, total=total, lang=meta.lang)
        page += len(c["raw_svgs"])
    svgs_to_pdf(svgs, pdf_path)
    if preview_dir is not None:
        svg_to_png(svgs[0], preview_dir / "score-page1.png")
        if len(svgs) > 1:
            svg_to_png(svgs[1], preview_dir / "score-page2.png")
    return {"pages": total, "toc": toc}
