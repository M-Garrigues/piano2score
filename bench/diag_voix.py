"""Diagnostic voix / portées de DuET (chaîne par défaut v5 = sorties `pse_notes`), sans retranscrire.

    .venv-bench/bin/python bench/diag_voix.py eval [--workers=3] [--no-omr]   # -> bench/results/diag_voix.csv
    .venv-bench/bin/python bench/diag_voix.py report                          # résumé par groupe (stdout)
    .venv-bench/bin/python bench/diag_voix.py worst [ID]                      # mesures les plus fautives
    .venv-bench/bin/python bench/diag_voix.py one EST.musicxml REF.musicxml   # métriques sur une paire

Métriques (notes appariées à la référence comme dans `metrics.spelling` : alignement difflib des
suites de hauteurs MIDI triées par attaque puis hauteur, prolongations liées exclues) :
- `staff_acc`  : part des notes appariées écrites sur la bonne portée (main droite / gauche) ;
- `voice_p/r/f`: F1 des arêtes de voix — arête = (note, note de l'accord suivant de la même voix),
  voix = (portée, numéro de voix MusicXML), continuée d'une mesure à l'autre ; calcul restreint aux
  notes appariées (les erreurs de notes ne sont pas comptées comme erreurs de voix) ;
- `voice_f_staffonly` : mêmes arêtes avec « voix » = portée seule (F1 de flux par main ; isole les
  erreurs de portée des erreurs de découpage en voix à l'intérieur d'une portée) ;
- `chord_f`    : F1 des paires de notes simultanées d'une même voix (regroupement en accords) ;
- `nv_est/nv_ref` : nombre moyen de voix (non vides) par mesure et portée, `nv_absdiff` : écart
  absolu moyen par (mesure de référence, portée) calculé sur les notes appariées ;
- `ned_nr` / `ned_nr_oracle` : OMR-NED musicdiff (niveau notes et silences ; musicdiff 4.x ignore les
  voix à tous les niveaux) sur la sortie telle quelle, puis après correction par un oracle de portée
  (`staff_oracle` : notes appariées mal placées déplacées sur la bonne portée) : la baisse d'ED mesure la
  part de l'OMR-NED imputable aux portées. `merge_staves` (fusion des portées) a été essayé et écarté :
  il ajoute du bruit (silences des deux mains mélangés).
"""
from __future__ import annotations

import json
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULTS  # noqa: E402

CSV = RESULTS / "diag_voix.csv"
VARIANT = "pse_notes"  # chaîne par défaut v5 (mesure v4 + orthographe `spelling`)


# ---------------------------------------------------------------------------- extraction
def staves(s) -> list:
    """Les deux premières portées non vides (certaines références ont des portées vides en tête)."""
    ps = [p for p in s.parts if len(p.flatten().notes)]
    return ps[:2]


def notes_of(xml, keep: bool = False):
    """Notes avec attaque absolue (noires), MIDI, portée, voix, n° de mesure (index dans la portée).
    `keep` : renvoie aussi la partition music21 et garde l'objet note/accord et sa mesure."""
    from metrics import _load
    s = _load(xml) if isinstance(xml, (str, Path)) else xml
    out = []
    for si, part in enumerate(staves(s)):
        for mi, m in enumerate(part.getElementsByClass("Measure")):
            mo = float(m.getOffsetBySite(part))
            groups = [(str(v.id), v) for v in m.voices] or [("1", m)]
            if m.voices:  # notes hors voix dans une mesure qui a des voix
                loose = [n for n in m.notes]
                if loose:
                    groups.append(("1", m))
            for vid, cont in groups:
                for n in cont.notes:
                    if n.duration.isGrace:
                        continue
                    if n.tie is not None and n.tie.type in ("stop", "continue"):
                        continue
                    off = mo + float(n.getOffsetBySite(cont)) + (float(cont.getOffsetBySite(m)) if cont is not m else 0.0)
                    for p in n.pitches:
                        d = {"off": round(off, 4), "midi": int(p.midi), "staff": si, "voice": vid, "meas": mi}
                        if keep:
                            d.update(el=n, pitch=p, cont=cont, m=m)
                        out.append(d)
    out.sort(key=lambda x: (x["off"], x["midi"]))
    return (out, s) if keep else out


def align(e, r) -> dict[int, int]:
    import difflib
    sm = difflib.SequenceMatcher(None, [x["midi"] for x in e], [x["midi"] for x in r], autojunk=False)
    m = {}
    for a, b, size in sm.get_matching_blocks():
        for i in range(size):
            m[a + i] = b + i
    return m


def _groups(notes, idx, key):
    """Par voix : liste d'accords (listes d'indices) triés par attaque."""
    by = defaultdict(lambda: defaultdict(list))
    for i in idx:
        n = notes[i]
        by[key(n)][n["off"]].append(i)
    return {k: [v[o] for o in sorted(v)] for k, v in by.items()}


def edges(notes, idx, key):
    seq, chord = set(), set()
    for chords in _groups(notes, idx, key).values():
        for c in chords:
            for a in c:
                for b in c:
                    if a < b:
                        chord.add((a, b))
        for c1, c2 in zip(chords, chords[1:]):
            for a in c1:
                for b in c2:
                    seq.add((a, b))
    return seq, chord


def _prf(est, ref):
    tp = len(est & ref)
    p = tp / len(est) if est else 1.0
    r = tp / len(ref) if ref else 1.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def voice_metrics(est_xml, ref_xml, per_measure: bool = False) -> dict:
    e, r = notes_of(est_xml), notes_of(ref_xml)
    m = align(e, r)
    inv = {v: k for k, v in m.items()}
    n = len(m)
    res = {"n_est": len(e), "n_ref": len(r), "n_match": n, "match_ref": n / max(len(r), 1)}
    staff_ok = sum(e[a]["staff"] == r[b]["staff"] for a, b in m.items())
    res["staff_acc"] = staff_ok / n if n else None
    # proportion de notes de la référence en main droite / gauche mal placées
    key_full = lambda x: (x["staff"], x["voice"])  # noqa: E731
    key_nost = lambda x: x["voice"]  # noqa: E731
    key_staff = lambda x: x["staff"]  # noqa: E731
    ref_idx = sorted(m.values())
    est_idx = sorted(m.keys())
    for tag, key in (("", key_full), ("_staffonly", key_staff)):
        rs, rc = edges(r, ref_idx, key)
        es, ec = edges(e, est_idx, key)
        es = {tuple(sorted((m[a], m[b]))) for a, b in es}
        ec = {tuple(sorted((m[a], m[b]))) for a, b in ec}
        rs = {tuple(sorted(x)) for x in rs}
        p, rr, f = _prf(es, rs)
        res[f"vtp{tag}"], res[f"vne{tag}"], res[f"vnr{tag}"] = len(es & rs), len(es), len(rs)
        res[f"voice_p{tag}"], res[f"voice_r{tag}"], res[f"voice_f{tag}"] = p, rr, f
        if not tag:
            rc = {tuple(sorted(x)) for x in rc}
            res["chord_p"], res["chord_r"], res["chord_f"] = _prf(ec, rc)
            res["ctp"], res["cne"], res["cnr"] = len(ec & rc), len(ec), len(rc)
            res["_es"], res["_rs"] = es, rs
    # voix par (mesure, portée)
    def nv(notes):
        c = defaultdict(set)
        for x in notes:
            c[(x["meas"], x["staff"])].add(x["voice"])
        return sum(len(v) for v in c.values()) / max(len(c), 1)
    res["nv_est"], res["nv_ref"] = nv(e), nv(r)
    cr, ce = defaultdict(set), defaultdict(set)
    for a, b in m.items():
        k = (r[b]["meas"], r[b]["staff"])
        cr[k].add(r[b]["voice"])
        ce[k].add((e[a]["staff"], e[a]["voice"]))
    res["nv_absdiff"] = sum(abs(len(ce[k]) - len(cr[k])) for k in cr) / max(len(cr), 1)
    res["nv_more"] = sum(len(ce[k]) > len(cr[k]) for k in cr) / max(len(cr), 1)
    res["nv_less"] = sum(len(ce[k]) < len(cr[k]) for k in cr) / max(len(cr), 1)
    if per_measure:
        pm = defaultdict(lambda: Counter())
        for a, b in m.items():
            k = r[b]["meas"]
            pm[k]["n"] += 1
            pm[k]["staff_err"] += e[a]["staff"] != r[b]["staff"]
        for x in r:
            pm[x["meas"]]["dens"] += 1
        for (a, b) in res["_rs"] - res["_es"]:
            pm[r[a]["meas"]]["miss_edge"] += 1
        for (a, b) in res["_es"] - res["_rs"]:
            pm[r[a]["meas"]]["bad_edge"] += 1
        for (a, b) in res["_rs"]:
            pm[r[a]["meas"]]["ref_edge"] += 1
        nvr = defaultdict(set)
        for x in r:
            nvr[x["meas"]].add((x["staff"], x["voice"]))
        for k in pm:
            pm[k]["nv_ref"] = len(nvr[k])
        res["per_measure"] = pm
        res["_r"] = r
    del res["_es"], res["_rs"]
    return res


# ---------------------------------------------------------------------------- OMR-NED fusionné
def merge_staves(xml, out: Path) -> None:
    """Fusionne la portée 2 dans la portée 1 (chaque voix devient une voix de la portée 1)."""
    import music21 as m21
    from metrics import _load
    s = _load(xml)
    parts = list(s.parts)
    if len(parts) < 2:
        s.write("musicxml", fp=str(out))
        return
    p1, p2 = parts[0], parts[1]
    m1s, m2s = list(p1.getElementsByClass("Measure")), list(p2.getElementsByClass("Measure"))
    for m1, m2 in zip(m1s, m2s):
        def wrap(m, prefix):
            if m.voices:
                vs = list(m.voices)
                for el in list(m.notesAndRests):
                    m.remove(el)
            else:
                v = m21.stream.Voice()
                for el in list(m.notesAndRests):
                    o = el.getOffsetBySite(m)
                    m.remove(el)
                    v.insert(o, el)
                vs = [v]
                m.insert(0, v)
            for i, v in enumerate(vs):
                v.id = f"{prefix}{i + 1}"
            return vs
        wrap(m1, "R")
        for v in wrap(m2, "L"):
            o = v.getOffsetBySite(m2)
            m2.remove(v)
            m1.insert(o, v)
        for c in list(m1.getElementsByClass("Clef")):
            m1.remove(c)
    s.remove(p2)
    s.write("musicxml", fp=str(out))


def staff_oracle(est_xml, ref_xml, out: Path) -> int:
    """Sortie corrigée par un oracle de portée : chaque note appariée écrite sur la mauvaise portée est
    déplacée (même attaque, même durée) dans une voix ajoutée de l'autre portée ; rien d'autre ne change.
    Renvoie le nombre de hauteurs déplacées."""
    import music21 as m21
    e, s = notes_of(est_xml, keep=True)
    r = notes_of(ref_xml)
    mp = align(e, r)
    moves = defaultdict(list)  # id(el) -> [pitches à déplacer]
    info = {}
    for a, b in mp.items():
        if e[a]["staff"] != r[b]["staff"] and e[a]["staff"] < 2 and r[b]["staff"] < 2:
            moves[id(e[a]["el"])].append(e[a]["pitch"])
            info[id(e[a]["el"])] = e[a]
            e[a]["loc"] = e[a]["off"] - float(e[a]["m"].offset)
    parts = staves(s)
    dest_voices = defaultdict(list)  # (staff, meas) -> [(voice, end)]
    nmoved = 0
    for k, pitches in moves.items():
        d = info[k]
        el, cont, m = d["el"], d["cont"], d["m"]
        tgt_staff = 1 - d["staff"]
        tm = list(parts[tgt_staff].getElementsByClass("Measure"))
        if d["meas"] >= len(tm):
            continue
        tm = tm[d["meas"]]
        loc = d["loc"]
        ql = el.duration.quarterLength
        if len(pitches) == len(el.pitches):
            m.remove(el, recurse=True)
            new = el
        else:
            keepp = [p for p in el.pitches if all(p is not q for q in pitches)]
            if isinstance(el, m21.chord.Chord):
                for p in pitches:
                    el.remove(p)
            new = m21.chord.Chord([m21.pitch.Pitch(p.nameWithOctave) for p in pitches]) if len(pitches) > 1 \
                else m21.note.Note(m21.pitch.Pitch(pitches[0].nameWithOctave))
            new.duration = m21.duration.Duration(ql)
            _ = keepp
        nmoved += len(pitches)
        slots = dest_voices[(tgt_staff, d["meas"])]
        for i, (v, end) in enumerate(slots):
            if end <= loc + 1e-6:
                break
        else:
            if not tm.voices:  # convertir le contenu existant en voix
                v0 = m21.stream.Voice()
                v0.id = "89"
                for x in list(tm.notesAndRests):
                    o = x.getOffsetBySite(tm)
                    tm.remove(x)
                    v0.insert(o, x)
                tm.insert(0, v0)
            v = m21.stream.Voice()
            v.id = str(90 + len(slots))
            tm.insert(0, v)
            slots.append((v, 0.0))
            i = len(slots) - 1
        v.insert(loc, new)
        slots[i] = (v, loc + ql)
    s.write("musicxml", fp=str(out))
    return nmoved


def omr_pair(est_xml, ref_xml) -> dict:
    import musicdiff
    from musicdiff import DetailLevel

    def ned(a, b):
        mm = musicdiff._diff_omr_ned_metrics(Path(a), Path(b), DetailLevel.NotesAndRests)
        return (float(mm.omr_ned), int(mm.omr_edit_distance), int(mm.gt_numsyms + mm.pred_numsyms)) if mm else (None, None, None)

    out = {}
    try:
        out["ned_nr"], out["ed_nr"], out["syms_nr"] = ned(est_xml, ref_xml)
        with tempfile.TemporaryDirectory() as td:
            ge = Path(td) / "e.musicxml"
            out["staff_moved"] = staff_oracle(est_xml, ref_xml, ge)
            out["ned_nr_oracle"], out["ed_nr_oracle"], out["syms_nr_oracle"] = ned(ge, ref_xml)
    except Exception as ex:  # noqa: BLE001
        out["omr_error"] = repr(ex)[:200]
    return out


# ---------------------------------------------------------------------------- banc
def bench_items(variant: str = VARIANT):
    """(élément, MusicXML estimé) ; `variant` = variante v5 (défaut `pse_notes`) ou `svsep`."""
    import spell_v5 as s5
    for it in s5.items():
        if variant == "svsep":
            est = s5.V5 / "svsep" / it["group"] / it["cond"] / it["id"] / "score.musicxml"
            if est.exists():
                yield it, est
            continue
        est = s5.vdir(variant, it) / "score.musicxml"
        if not est.exists():
            est = s5.vdir("base", it) / "score.musicxml"
        yield it, est


def _one(args):
    it, est, do_omr = args
    row = {"group": it["group"], "cond": it["cond"], "id": it["id"]}
    try:
        vm = voice_metrics(est, it["ref_score"])
        row.update({k: v for k, v in vm.items() if not k.startswith("_")})
    except Exception as ex:  # noqa: BLE001
        row["voice_error"] = repr(ex)[:200]
    if do_omr:
        cache = Path(est).parent / "eval_diagvoix_omr.json"
        if cache.exists():
            row.update(json.loads(cache.read_text()))
        else:
            o = omr_pair(est, it["ref_score"])
            cache.write_text(json.dumps(o))
            row.update(o)
    return row


def evaluate(workers: int = 3, do_omr: bool = True, variant: str = VARIANT) -> None:
    import pandas as pd
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(it, est, do_omr) for it, est in bench_items(variant)]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_one, jobs))
    df = pd.DataFrame(rows)
    # mesures existantes (MV2H voix, MUSTER voix / main) : CSV v5, variante pse_notes (ou source)
    v5 = pd.read_csv(RESULTS / "spell_v5_eval.csv")
    keep = ["mv2h_voice", "muster_voice", "muster_hand", "omr_ned", "omr_ned_notes"]
    ext = []
    for _, r in df.iterrows():
        sub = v5[(v5.id == r["id"]) & (v5.cond == r["cond"])]
        row = sub[sub.variant == VARIANT]
        if len(row) and isinstance(row.iloc[0].get("same_as"), str):
            row = sub[sub.variant == row.iloc[0]["same_as"]]
        ext.append({k: (row.iloc[0][k] if len(row) else None) for k in keep})
    df = pd.concat([df, pd.DataFrame(ext)], axis=1)
    out = _csv(variant)
    df.to_csv(out, index=False)
    print(f"-> {out}")


def _csv(variant: str = VARIANT) -> Path:
    return CSV if variant == VARIANT else CSV.with_name(f"diag_voix_{variant}.csv")


def report(variant: str = VARIANT) -> None:
    import pandas as pd
    df = pd.read_csv(_csv(variant))
    if "ed_nr" in df:
        df["staff_share_nr"] = (df.ed_nr - df.ed_nr_oracle) / df.ed_nr
    cols = ["staff_acc", "voice_f", "voice_f_staffonly", "chord_f", "nv_est", "nv_ref", "nv_absdiff",
            "mv2h_voice", "muster_voice", "muster_hand", "ned_nr", "ned_nr_oracle", "staff_share_nr"]
    cols = [c for c in cols if c in df]
    pd.set_option("display.width", 250)
    print(df.groupby("group")[cols].mean().round(3).to_string())
    # micro-moyennes
    for g, d in df.groupby("group"):
        line = f"{g}: n={len(d)} notes app.={int(d.n_match.sum())}"
        if "ed_nr" in d:
            line += f" | ED notes&silences {int(d.ed_nr.sum())} -> oracle portée {int(d.ed_nr_oracle.sum())} " \
                    f"(part portée {(d.ed_nr.sum() - d.ed_nr_oracle.sum()) / d.ed_nr.sum():.1%})"
        for t, a, b, c in (("voix", "vtp", "vne", "vnr"), ("voix/portée seule", "vtp_staffonly", "vne_staffonly", "vnr_staffonly"), ("accords", "ctp", "cne", "cnr")):
            P, R = d[a].sum() / d[b].sum(), d[a].sum() / d[c].sum()
            line += f" | F1 {t} micro {2 * P * R / (P + R):.3f} (P {P:.3f} R {R:.3f})"
        line += f" | staff_acc micro {(d.staff_acc * d.n_match).sum() / d.n_match.sum():.3f}"
        print(line)
    print(df[["group", "id"] + cols].round(3).to_string())


def worst(only=None, k: int = 4) -> None:
    for it, est in bench_items():
        if only and only not in it["id"]:
            continue
        vm = voice_metrics(est, it["ref_score"], per_measure=True)
        pm = vm["per_measure"]
        rows = sorted(pm.items(), key=lambda kv: -(kv[1]["staff_err"] + kv[1]["bad_edge"] + kv[1]["miss_edge"]))
        print(f"== {it['group']} {it['id']}  staff_acc={vm['staff_acc']:.3f} voice_f={vm['voice_f']:.3f}")
        for mi, c in rows[:k]:
            print(f"   mesure réf. idx {mi + 1}: notes={c['dens']} voix_réf={c['nv_ref']} portée_err={c['staff_err']}"
                  f" arêtes_réf={c['ref_edge']} manquées={c['miss_edge']} fausses={c['bad_edge']}")


def density_split() -> None:
    """Erreurs selon la densité (notes par mesure, quartiles) et le nombre de voix de la référence."""
    import pandas as pd
    rows = []
    for it, est in bench_items():
        vm = voice_metrics(est, it["ref_score"], per_measure=True)
        for mi, c in vm["per_measure"].items():
            rows.append({"group": it["group"], "id": it["id"], "meas": mi, **c})
    d = pd.DataFrame(rows).fillna(0)
    d["dq"] = d.groupby("id")["dens"].transform(lambda x: pd.qcut(x.rank(method="first"), 4, labels=False))
    d["nvb"] = d.nv_ref.clip(upper=5)
    for by in ("dq", "nvb"):
        g = d.groupby(["group", by])[["n", "staff_err", "ref_edge", "miss_edge", "bad_edge"]].sum()
        g["staff_err_rate"] = g.staff_err / g.n
        g["edge_err_rate"] = (g.miss_edge + g.bad_edge) / (2 * g.ref_edge).clip(lower=1)
        print(g[["n", "staff_err_rate", "edge_err_rate"]].round(3).to_string())


if __name__ == "__main__":
    a = sys.argv[1:]
    opts = {x.split("=")[0]: (x.split("=") + [True])[1] for x in a if x.startswith("--")}
    pos = [x for x in a if not x.startswith("--")]
    cmd = pos[0] if pos else "report"
    if cmd == "eval":
        evaluate(int(opts.get("--workers", 3)), "--no-omr" not in opts, opts.get("--variant", VARIANT))
    elif cmd == "report":
        report(opts.get("--variant", VARIANT))
    elif cmd == "worst":
        worst(pos[1] if len(pos) > 1 else None)
    elif cmd == "density":
        density_split()
    elif cmd == "one":
        print({k: v for k, v in voice_metrics(pos[1], pos[2]).items() if not k.startswith("_")})
