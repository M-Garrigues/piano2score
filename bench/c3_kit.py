"""Banc C3 — kit d'évaluation humaine (procédure : bench/c3_eval_humaine/procedure.md).

    .venv-bench/bin/python bench/c3_kit.py pack --session S01 [--evaluateurs E1,E2,E3] [--avec-references]
    .venv-bench/bin/python bench/c3_kit.py agrege --session S01

`pack` : data/c3/<session>/<code>/{audio.wav, partition.pdf} + grille_<session>.csv (ordre mélangé par
évaluateur, graine = nom de session) + cle.json (code -> cas, à ne pas montrer aux évaluateurs).
`agrege` : lit data/c3/<session>/remplies/*.csv -> bench/results/c3_<session>.{md,csv}.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import string
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, RESULTS, ROOT  # noqa: E402

KIT = ROOT / "bench" / "c3_eval_humaine"
CRITERES = ["justesse", "rythme", "lisibilite", "mains", "globale"]


def _code(rng) -> str:
    return "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(5))


def _cut(src: Path, dst: Path, t0: float, t1: float) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0}", "-to", f"{t1}", "-i", str(src),
                    "-ac", "1", "-ar", "44100", str(dst)], check=True)


def _engrave(xml: Path, pdf: Path) -> bool:
    """Grave une partition de référence avec NOTRE moteur (même aspect que nos sorties, pour l'aveugle)."""
    code = ("import sys; from pathlib import Path; from piano2score import engrave as e; "
            "svgs = e.decorate_all(e.render_svgs(Path(sys.argv[1]))); e.svgs_to_pdf(svgs, Path(sys.argv[2]))")
    r = subprocess.run([str(ROOT / ".venv" / "bin" / "python"), "-c", code, str(xml), str(pdf)],
                       capture_output=True, text=True)
    return r.returncode == 0 and pdf.exists()


def pack(session: str, evaluateurs: list[str], avec_refs: bool) -> None:
    rng = random.Random(session)
    out = DATA / "c3" / session
    out.mkdir(parents=True, exist_ok=True)
    cle, protege = {}, False
    cas = json.loads((KIT / "cas.json").read_text())["cas"]
    for c in cas:
        base = ROOT / c["sortie_p2s"]
        audio = ROOT / c["audio"]
        if not base.exists() or not audio.exists():
            print(f"[C3] {c['id']} : sortie ou audio absent en local, ignoré"); continue
        protege |= c["droits"].startswith("protege")
        for e in c["extraits"]:
            code = _code(rng)
            d = out / code
            d.mkdir(exist_ok=True)
            _cut(audio, d / "audio.wav", e["debut_s"], e["fin_s"])
            shutil.copy(base / e["pdf"], d / "partition.pdf")
            cle[code] = {"cas": c["id"], "extrait": e.get("titre") or e.get("chapitre"), "type": "sortie_p2s",
                         "debut_s": e["debut_s"], "fin_s": e["fin_s"]}
    if avec_refs:  # étalonnage : extraits C2 (licences libres), notre sortie + la référence gravée
        from c2 import C2_DATA, C2_RUNS
        for d2 in sorted(C2_RUNS.glob("C2_*")):
            meta = json.loads((C2_DATA / d2.name / "meta.json").read_text())
            if not (d2 / "score.pdf").exists():
                continue
            for kind, pdf in (("sortie_p2s", d2 / "score.pdf"), ("reference", None)):
                code = _code(rng)
                d = out / code
                d.mkdir(exist_ok=True)
                shutil.copy(meta["audio"], d / "audio.wav")
                if pdf is None:
                    if not _engrave(Path(meta["ref_score"]), d / "partition.pdf"):
                        shutil.rmtree(d); continue
                else:
                    shutil.copy(pdf, d / "partition.pdf")
                cle[code] = {"cas": d2.name, "extrait": "C2", "type": kind}
    (out / "cle.json").write_text(json.dumps(cle, indent=1, ensure_ascii=False))
    rows = []
    for ev in evaluateurs:
        codes = list(cle)
        random.Random(session + ev).shuffle(codes)
        rows += [{"session": session, "evaluateur": ev, "code": k} for k in codes]
    cols = pd.read_csv(KIT / "grille.csv").columns
    pd.DataFrame(rows).reindex(columns=cols).to_csv(out / f"grille_{session}.csv", index=False)
    (out / "remplies").mkdir(exist_ok=True)
    print(f"[C3] {len(cle)} extraits -> {out} ; grille : grille_{session}.csv ; déposer les grilles remplies "
          f"dans {out / 'remplies'}")
    if protege:
        print("[C3] ATTENTION : session avec œuvres protégées : ne rien copier hors de cette machine ; "
              "supprimer le dossier après agrégation.")


def agrege(session: str) -> None:
    d = DATA / "c3" / session
    cle = json.loads((d / "cle.json").read_text())
    fs = sorted((d / "remplies").glob("*.csv"))
    if not fs:
        print("[C3] aucune grille remplie"); return
    g = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    for c in CRITERES:
        g[c] = pd.to_numeric(g[c], errors="coerce")
    g["cas"] = g.code.map(lambda k: cle.get(k, {}).get("cas"))
    g["type"] = g.code.map(lambda k: cle.get(k, {}).get("type"))
    g["extrait"] = g.code.map(lambda k: str(cle.get(k, {}).get("extrait")))
    g.drop(columns=["commentaire"], errors="ignore").to_csv(RESULTS / f"c3_{session}.csv", index=False)
    lines = [f"# Banc C3 — session {session}", "", f"{g.evaluateur.nunique()} évaluateurs, {g.code.nunique()} extraits.", ""]
    by = g.groupby(["type", "cas"])[CRITERES].agg(["mean", "std"]).round(2)
    lines += ["## Moyennes par cas", "", by.to_markdown(), ""]
    # accord entre évaluateurs : écart absolu moyen entre paires sur un même code
    gaps = []
    for _, grp in g.groupby("code"):
        v = grp["globale"].dropna().tolist()
        gaps += [abs(a - b) for i, a in enumerate(v) for b in v[i + 1:]]
    if gaps:
        lines += [f"Accord (note globale) : écart moyen entre évaluateurs {sum(gaps) / len(gaps):.2f} point ; "
                  f"{sum(x >= 2 for x in gaps)} paires à 2 points ou plus (à relire ensemble).", ""]
    lines += ["## Défauts principaux", "", g.defaut_principal.value_counts().to_markdown(), ""]
    (RESULTS / f"c3_{session}.md").write_text("\n".join(lines))
    print(f"[C3] -> {RESULTS / f'c3_{session}.md'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["pack", "agrege"])
    ap.add_argument("--session", required=True)
    ap.add_argument("--evaluateurs", default="E1,E2")
    ap.add_argument("--avec-references", action="store_true")
    a = ap.parse_args()
    if a.cmd == "pack":
        pack(a.session, a.evaluateurs.split(","), a.avec_references)
    else:
        agrege(a.session)


if __name__ == "__main__":
    main()
