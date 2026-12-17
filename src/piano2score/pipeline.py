"""Orchestration : ingest -> transcribe -> score -> engrave, avec mesure des temps.

Avec des chapitres (`chapters=` fichier, ou chapitres de la vidéo YouTube), le MIDI de jeu est
découpé par chapitre, DuET et la gravure tournent sur chaque morceau séparément, puis un PDF
combiné (page de titre + sommaire) est assemblé.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from . import STAGES

MIDI_SUFFIXES = {".mid", ".midi"}


def _is_midi(path: str | None) -> bool:
    return bool(path) and Path(path).suffix.lower() in MIDI_SUFFIXES and Path(path).is_file()


def resolve_metadata(source: str | None, ingest_meta: dict | None, *, title=None, subtitle=None,
                     composer=None, arranger=None, meta_url=None, midi=None, lang="fr"):
    """Titre, sous-titre, compositeur, arrangeur.

    Priorité : options explicites > oEmbed YouTube (titre, chaîne) > titre yt-dlp >
    nom de fichier nettoyé (seulement s'il reste un mot utile) > « Transcription pour piano ».
    """
    from . import ingest
    from .polish import Metadata, clean_filename_title, text

    info: dict = {}
    url = meta_url or (source if source and ingest.is_youtube(source) else None)
    oe = ingest.oembed(url) if url and ingest.is_youtube(url) else None
    if oe:
        info["oembed"] = oe
    oe_ok = oe if oe and not oe.get("error") else {}
    yt_title = (ingest_meta or {}).get("title") if (ingest_meta or {}).get("source_type") == "url" else None
    file_title = None
    for cand in (source, midi):
        if cand and not ingest.is_url(cand):
            stem = Path(cand).stem
            if stem.lower() in ("performance", "perf"):
                stem = Path(cand).resolve().parent.name
            file_title = clean_filename_title(stem)
            if file_title:
                break
    m = Metadata(lang=lang)
    m.title = title or oe_ok.get("title") or yt_title or file_title or text(lang, "title")
    online_title = oe_ok.get("title") or yt_title
    m.subtitle = subtitle or (online_title if title and online_title and online_title != title else None)
    m.composer = composer
    m.arranger = arranger
    channel = oe_ok.get("author_name") or (ingest_meta or {}).get("uploader")
    if channel and (not arranger or channel.lower() != arranger.lower()):
        m.performer = channel
    m.source_url = url or (source if source and ingest.is_url(source) else None)
    info["metadata"] = {"title": m.title, "subtitle": m.subtitle, "composer": m.composer,
                        "arranger": m.arranger, "performer": m.performer, "source_url": m.source_url}
    return m, info


def _load_chapters(chapters, ingest_meta, meta_url, result):
    from . import chapters as chap
    from . import ingest

    if chapters:
        result["chapters_source"] = str(chapters)
        return chap.parse_file(chapters)
    chs = chap.from_ytdlp(ingest_meta)
    if chs:
        result["chapters_source"] = "youtube (yt-dlp)"
        return chs
    if meta_url and ingest.is_youtube(meta_url):
        info = ingest.fetch_info(meta_url)
        result["chapters_lookup"] = {k: v for k, v in info.items() if k in ("error", "title")}
        chs = chap.from_ytdlp(info) if not info.get("error") else []
        if chs:
            result["chapters_source"] = "youtube (yt-dlp, métadonnées)"
        return chs
    return []


def run(source: str | None, out_dir: str, stage: str = "pdf", midi: str | None = None,
        backend: str = "auto", device: str = "cpu", *, title: str | None = None,
        subtitle: str | None = None, composer: str | None = None, arranger: str | None = None,
        meta_url: str | None = None, chapters: str | None = None,
        disabled_rules=(), global_analysis: bool = False, meter_robust: bool = True,
        pse_key: bool = False, key_authors: bool = True,
        transcribe_backend: str = "auto", duet_backend: str | None = None, lang: str = "fr") -> dict:
    """Exécute la chaîne et renvoie un résumé (chemins produits, temps, infos par étape).

    source   : URL (YouTube…) ou fichier local audio/vidéo. Un fichier .mid est traité comme --midi.
    out_dir  : dossier de sortie (créé si besoin ; les fichiers existants sont remplacés).
    stage    : "midi", "score" ou "pdf" (arrêt après l'étape indiquée).
    midi     : MIDI de jeu existant ; saute l'ingestion et la transcription audio -> MIDI.
    backend  : moteur MIDI -> partition : "auto" (DuET puis repli), "duet", "music21".
    transcribe_backend : moteur audio -> MIDI : "torch" (défaut, référence), "onnx" ou
               "onnx-int8" (onnxruntime, sans PyTorch ; voir docs/rust/phase1.md).
    duet_backend : calcul de DuET (MIDI -> partition) : "auto" (défaut : onnx si exporté, sinon torch), "torch" ou "onnx"
               (onnxruntime, sortie identique sur le banc B ; docs/rust/phase3.md).
    title… / meta_url : métadonnées (meta_url : URL YouTube lue par oEmbed pour une source locale).
    lang     : langue des textes imprimés sur la partition (pied de page, sommaire, titre par
               défaut) : "fr" (défaut) ou "en".
    chapters : fichier de chapitres (« m:ss Titre - Compositeur » par ligne).
    disabled_rules : règles de gravure à désactiver (voir polish.RULES).
    global_analysis : mesure et armure décidées sur le morceau entier, ou sur chaque chapitre
               (globalan.py) ; désactivé par défaut.
    meter_robust : règle `meter` v4 (meter_robust.py) : second suiveur Explore This!, vote avec
               abstention sur le niveau de pulsation, phase du premier temps ; activé par défaut.
    pse_key  : armure globale PSE à la place de l'armure principale de DuET (spelling.py) ;
               désactivé par défaut (la règle `spelling` ne ré-épelle alors que les notes).
    key_authors : réglage d'armure des auteurs de DuET (key_switch=20, key_model_cost=0,025) ;
               désactivé par défaut (rapports v3 et v5).
    """
    if stage not in STAGES:
        raise ValueError(f"stage doit être l'un de {STAGES}, pas {stage!r}")
    from .polish import LANGS, RULES

    if lang not in LANGS:
        raise ValueError(f"lang doit être l'un de {LANGS}, pas {lang!r}")

    disabled = frozenset(disabled_rules or ())
    unknown = disabled - set(RULES)
    if unknown:
        raise ValueError(f"Règles inconnues : {sorted(unknown)} (connues : {RULES})")
    if midi is None and _is_midi(source):
        midi = source
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # None = étape non exécutée (sautée par --midi ou arrêtée par --stage)
    timings: dict = {"ingest": None, "transcribe": None, "beats": None, "score": None,
                     "engrave": None}
    result: dict = {"source": source, "out_dir": str(out.resolve()), "stage": stage,
                    "files": {}, "steps": {}, "disabled_rules": sorted(disabled)}
    if global_analysis:
        result["global_analysis"] = True
    if meter_robust:
        result["meter_robust"] = True
    if pse_key:
        result["pse_key"] = True
    if key_authors:
        result["key_authors"] = True
    t_total = time.perf_counter()
    perf_mid = out / "performance.mid"
    audio_duration = None
    ingest_meta: dict | None = None

    def _finish():
        timings["total"] = round(time.perf_counter() - t_total, 3)
        timings["audio_duration"] = audio_duration
        if audio_duration and timings["total"]:
            timings["rtf_total"] = round(timings["total"] / audio_duration, 3)
        (out / "timings.json").write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
        result["timings"] = timings
        result["files"]["timings"] = str(out / "timings.json")
        (out / "run.json").write_text(json.dumps(result, indent=2, ensure_ascii=False,
                                                 default=str) + "\n", encoding="utf-8")
        return result

    # 1-2. audio -> MIDI de jeu
    have_audio = False
    if midi:
        if Path(midi).resolve() != perf_mid.resolve():
            shutil.copyfile(midi, perf_mid)
        result["steps"]["transcribe"] = {"skipped": True, "midi": str(Path(midi).resolve())}
        # source audio/vidéo donnée avec --midi : on la décode quand même, pour les temps
        # Beat This! (règle `meter`) ; elle doit être l'enregistrement dont vient le MIDI.
        if source and not _is_midi(source) and stage != "midi" and "meter" not in disabled \
                and backend != "music21":
            from . import ingest

            t = time.perf_counter()
            try:
                if not ingest.is_url(source) and \
                        Path(source).resolve() == (out / "audio.wav").resolve():
                    raise FileExistsError("source déjà décodée dans le dossier de sortie")
                ingest_meta = ingest.run(source, out)
                have_audio = True
                result["steps"]["ingest"] = {k: v for k, v in ingest_meta.items()
                                             if k != "description"}
                result["files"]["audio"] = str(out / "audio.wav")
            except FileExistsError:
                have_audio = True
            except Exception as exc:  # noqa: BLE001
                result["steps"]["ingest"] = {"error": f"{type(exc).__name__}: {exc}"}
            timings["ingest"] = round(time.perf_counter() - t, 3)
    else:
        from . import ingest, transcribe

        t = time.perf_counter()
        ingest_meta = ingest.run(source, out)
        timings["ingest"] = round(time.perf_counter() - t, 3)
        have_audio = True
        audio_duration = ingest_meta.get("audio_duration_s")
        result["steps"]["ingest"] = {k: v for k, v in ingest_meta.items() if k != "description"}
        result["files"]["audio"] = str(out / "audio.wav")

        t = time.perf_counter()
        if transcribe_backend == "auto":  # ONNX (parité exacte) si modèles exportés, sinon PyTorch
            try:
                import onnxruntime  # noqa: F401
                from .fast import transkun_onnx as _tk

                ok = (_tk.model_dir() / "transkun_core.onnx").exists()
            except Exception:  # noqa: BLE001
                ok = False
            transcribe_backend = "onnx" if ok else "torch"
        result["transcribe_backend"] = transcribe_backend
        if transcribe_backend in ("onnx", "onnx-int8"):
            from .fast import transkun_onnx

            result["steps"]["transcribe"] = transkun_onnx.run(
                out / "audio.wav", perf_mid, int8=transcribe_backend == "onnx-int8")
        elif transcribe_backend == "torch":
            result["steps"]["transcribe"] = transcribe.run(out / "audio.wav", perf_mid,
                                                           device=device)
        else:
            raise ValueError(f"transcribe_backend inconnu : {transcribe_backend!r}")
        timings["transcribe"] = round(time.perf_counter() - t, 3)
    result["files"]["performance_midi"] = str(perf_mid)
    import pretty_midi

    pm = pretty_midi.PrettyMIDI(str(perf_mid))
    if audio_duration is None:
        audio_duration = round(float(pm.get_end_time()), 3)
        result["audio_duration_from"] = "midi_end_time"

    meta, minfo = resolve_metadata(source, ingest_meta, title=title, subtitle=subtitle,
                                   composer=composer, arranger=arranger, meta_url=meta_url,
                                   midi=midi, lang=lang)
    result["steps"]["metadata"] = minfo
    result["title"] = meta.title
    if stage == "midi":
        return _finish()

    from . import engrave, polish, score, spelling
    from . import chapters as chap

    eng_cfg = polish.duet_engraving_config(disabled)
    if key_authors:
        eng_cfg.update(polish.DUET_KEY_AUTHORS)
    result["engraving_config"] = eng_cfg
    chs = _load_chapters(chapters, ingest_meta, meta_url, result)

    # 2b. temps et premiers temps (Beat This!) pour la règle `meter`
    beat_info = None
    if "meter" not in disabled and backend != "music21":
        from . import beats

        t = time.perf_counter()
        try:
            beat_info = beats.track(out / "audio.wav" if have_audio else None, pm=pm,
                                    device=device)
            if meter_robust and have_audio:
                from . import meter_robust as mr

                if mr.available():
                    try:
                        beat_info["explore_this"] = mr.track_explore(out / "audio.wav", device=device)
                    except Exception as exc:  # noqa: BLE001 — Beat This! seul
                        beat_info["explore_this_error"] = f"{type(exc).__name__}: {exc}"
                else:
                    beat_info["explore_this_error"] = "paquet explore_this absent"
            (out / "beats.json").write_text(json.dumps(beat_info) + "\n", encoding="utf-8")
            result["files"]["beats"] = str(out / "beats.json")
            result["steps"]["beats"] = {k: (len(v) if isinstance(v, list) else
                                            {kk: (len(vv) if isinstance(vv, list) else vv)
                                             for kk, vv in v.items()} if isinstance(v, dict) else v)
                                        for k, v in beat_info.items()}
        except Exception as exc:  # noqa: BLE001
            result["steps"]["beats"] = {"error": f"{type(exc).__name__}: {exc}"}
        timings["beats"] = round(time.perf_counter() - t, 3)

    # 3. MIDI -> MusicXML (+ règles de gravure)
    t = time.perf_counter()
    review: list = []
    if not chs:
        info, items = score.transcribe_score(perf_mid, out / "score.musicxml", out / "duet",
                                             meta.title, backend=backend, device=device,
                                             engraving_config=eng_cfg, disabled=disabled,
                                             beat_info=beat_info,
                                             global_analysis=global_analysis,
                                             meter_robust=meter_robust,
                                             duet_backend=duet_backend)
        if info.get("backend") == "duet":
            info["spelling"] = spelling.apply(out / "score.musicxml", disabled, pse_key)
        info["polish"] = polish.polish_musicxml(out / "score.musicxml", meta, disabled)
        review = items
        result["steps"]["score"] = info
    else:
        cdir = out / "chapters"
        if cdir.exists():
            shutil.rmtree(cdir)
        cdir.mkdir(parents=True)
        review += chap.snap_cuts(chs, pm)
        names = [f"{i:02d}-{chap.slug(c.title)}" for i, c in enumerate(chs, 1)]
        mids = chap.split_midi(pm, chs, cdir, names)
        xmls, infos = [], []
        for i, (c, name, mid) in enumerate(zip(chs, names, mids), 1):
            tc = time.perf_counter()
            xml = cdir / f"{name}.musicxml"
            cbeats = None
            if beat_info is not None:
                from . import beats

                cbeats = beats.window(beat_info, c.cut, c.end)
            info, items = score.transcribe_score(mid, xml, cdir / f"duet-{i:02d}", c.title,
                                                 backend=backend, device=device,
                                                 engraving_config=eng_cfg, disabled=disabled,
                                                 beat_info=cbeats,
                                                 global_analysis=global_analysis,
                                                 meter_robust=meter_robust,
                                             duet_backend=duet_backend)
            if info.get("backend") == "duet":
                info["spelling"] = spelling.apply(xml, disabled, pse_key)
            cmeta = polish.Metadata(title=c.title, subtitle=f"{meta.title} ({i}/{len(chs)})",
                                    composer=c.composer, arranger=meta.arranger,
                                    performer=meta.performer, source_url=None, lang=lang)
            info["polish"] = polish.polish_musicxml(xml, cmeta, disabled)
            for it in items:
                it["chapter"] = i
                it["chapter_title"] = c.title
            review += items
            info["seconds"] = round(time.perf_counter() - tc, 3)
            info["chapter"] = c.to_dict()
            infos.append(info)
            xmls.append(xml)
        polish.merge_chapters(xmls, [c.title for c in chs], out / "score.musicxml", meta)
        result["steps"]["score"] = {"backend": infos[0].get("backend") if infos else None,
                                    "chapters": infos}
        result["files"]["chapters_dir"] = str(cdir)
    timings["score"] = round(time.perf_counter() - t, 3)
    (out / "review.json").write_text(json.dumps(review, indent=1, ensure_ascii=False) + "\n",
                                     encoding="utf-8")
    result["files"]["musicxml"] = str(out / "score.musicxml")
    result["files"]["review"] = str(out / "review.json")
    if stage == "score":
        return _finish()

    # 4. MusicXML -> PDF
    t = time.perf_counter()
    if not chs:
        einfo = engrave.run(out / "score.musicxml", out, lang=lang)
        einfo.pop("raw_svgs", None)
        result["steps"]["engrave"] = einfo
    else:
        book = []
        for i, (c, name) in enumerate(zip(chs, names), 1):
            einfo = engrave.run(cdir / f"{name}.musicxml", cdir, pdf_name=f"{name}.pdf",
                                png_name=f"{name}-page1.png", lang=lang)
            book.append({"title": c.title, "composer": c.composer,
                         "raw_svgs": einfo.pop("raw_svgs"), "start": chap.fmt_time(c.start)})
            result["steps"]["score"]["chapters"][i - 1]["pages"] = einfo["pages"]
        binfo = engrave.build_book(meta, book, out / "score.pdf", preview_dir=out)
        result["steps"]["engrave"] = binfo
        result["files"]["preview_png_2"] = str(out / "score-page2.png")
    timings["engrave"] = round(time.perf_counter() - t, 3)
    result["files"]["pdf"] = str(out / "score.pdf")
    result["files"]["preview_png"] = str(out / "score-page1.png")
    return _finish()
