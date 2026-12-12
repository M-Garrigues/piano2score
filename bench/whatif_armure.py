"""Expérience « et si » : réorthographie la sortie p2s dans l'armure de la référence et recalcule OMR-NED."""
import sys, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import music21 as m21, metrics
from common import *
m={it['id']:it for it in json.load(open(BENCH_DATA/'manifest.json'))['B']}
out={}
for iid, target in [('B11_Schubert_Impromptu_op.90_D.899_4_no_repeat',-4),('B07_Chopin_Polonaises_53',-4),('B02_Bach_Fugue_bwv_858',6)]:
    est=RUNS/'p2s'/'B'/iid/'score.musicxml'
    s=m21.converter.parse(str(est))
    for ks in s.recurse().getElementsByClass(m21.key.KeySignature):
        ks.sharps=target
    for n in s.recurse().notes:
        for p in n.pitches:
            if target<0 and p.accidental is not None and p.accidental.alter>0: p.getEnharmonic(inPlace=True)
            if target>0 and p.accidental is not None and p.accidental.alter<0: p.getEnharmonic(inPlace=True)
            if target>0 and p.name in ('F','C') and target>=6 and p.name=='F': p.getEnharmonic(inPlace=True)  # Fa -> Mi#
    f=str(RUNS/'p2s'/'B'/iid/'score_respelled_whatif.musicxml')
    s.write('musicxml', fp=f)
    r=metrics.omr_ned(f, m[iid]['ref_score'])
    out[iid]={'avant':json.load(open(RUNS/'p2s'/'B'/iid/'eval_omrned.json'))['omr_ned'],'apres_armure_corrigee':r['omr_ned']}
    print(iid, out[iid], flush=True)
save_json(RESULTS/'whatif_armure.json', out)
