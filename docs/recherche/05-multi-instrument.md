# 05 — Multi-instrument : faut-il un modèle généraliste, et quand ? (déc. 2026)

Revue rapide d'environ 30 min, pas exhaustive. Elle complète `01-audio-vers-midi.md` (§3.5, §3.6, §3.8).
Légende : ✅ chiffre lu dans la source (tableau de résultats du papier ou fiche du modèle) ; ⚠️ chiffre de seconde main ou non revérifié ; ❓ inconnu.
Mise en garde : les chiffres viennent de jeux de test différents et ne sont **pas comparables d'une ligne à l'autre**.

## 0. Verdict en 6 lignes
1. **Ne remplaçons pas Transkun par un modèle généraliste.** Sur le piano, même le meilleur multi-instrument ouvert (YourMT3+) reste en dessous du spécialiste, surtout en offset et en vélocité. Le vrai coût serait côté partition : DuET est spécifique au piano.
2. **L'audio→MIDI multi-instrument fonctionne bien sur des pistes propres** (Slakh, GuitarSet, cordes : F1 onset 84 à 92), **mais mal sur de la musique réelle mixée** (MuScriptor, le meilleur en 2026 : multi F1 de 20 à 35 sur RWC et Bach10).
3. **Le maillon manquant est le MIDI multi-pistes → partition lisible.** Aucun équivalent de DuET n'existe pour le quatuor ou le groupe pop. Aujourd'hui, c'est la quantification de music21 ou MuseScore, de qualité « brouillon ».
4. **Architecture recommandée : un routeur et des spécialistes, chacun avec sa sortie partition**, et pas un modèle généraliste.
5. **Priorité** : (a) chant / mélodie + accords (lead sheet), (b) guitare + tablature, (c) instrument monodique seul (violon, flûte), (d) ensemble / groupe complet en dernier.
6. **Quand** : après la V1 piano (métriques 1 à 3 tenues). Lead sheet en V2, guitare en V2/V3, ensemble au mieux en V3, en mode « brouillon ».

## 1. Audio → MIDI multi-instrument : l'état des lieux

### 1.1 Modèles
| Modèle | Année | Type | Licence code / poids | CPU / ONNX | Remarque |
|---|---|---|---|---|---|
| **MT3** (Google) | 2022 | T5 seq2seq | Apache-2.0 / Apache-2.0 ⚠️ | JAX/T5X, lent ; pas d'ONNX | Référence historique ; dépassé |
| **YourMT3+** (QMUL) | 2024 | PerceiverTF + MoE, seq2seq | **GPL-3.0** / ❓ | lent ; pas d'ONNX ❓ | Meilleur sur les benchmarks académiques |
| **MIROS** (vainqueur AMT Challenge 2025) | 2026 | YourMT3+ avec encodeur MusicFM et décodeurs par groupe d'instruments | ❓ | GPU | +0,6 pt seulement sur YourMT3+ |
| **MuScriptor** (Kyutai + Mirelo) | 07/2026 | décodeur seul, 60 M à 1,3 Md de params, 11 000 h réelles + synthétique + RL | MIT / **CC BY-NC 4.0** | `small` sur CPU ; `large` sur GPU | Le plus robuste sur audio réel ; conditionnement par instruments présents |
| **Basic Pitch** (Spotify) | 2022 | CNN 17 k params, agnostique | Apache-2.0 / Apache-2.0 ✅ | **ONNX / TFLite / CoreML officiels**, ~1 s par min | Pas d'étiquette d'instrument ; qualité faible en polyphonie |
| **Harmonica** (BandLab) | 2026 | CNN harmonique léger | pas de code ❓ | ONNX, très rapide | Montre qu'un « Basic Pitch moderne » est faisable |
| Séparation (**Demucs v4**, **BS-RoFormer / Mel-RoFormer**) puis transcription par piste | 2023-25 | cascade | Demucs MIT (dépôt archivé) ; BS-RoFormer : code MIT, poids communautaires de licence variable ⚠️ | Demucs sur CPU ≈ temps réel ⚠️ ; RoFormer lourd | Séparateur sur 4 stems (voix / basse / batterie / autre) : la catégorie « autre » mélange piano, guitare et cordes |

### 1.2 Qualité chiffrée (F1 onset sauf mention contraire)
**YourMT3+ (YPTF.MoE+M), tableau 2 du papier ✅**, comparé à MT3 et au meilleur résultat publié avant lui :

| Jeu de test | YourMT3+ | MT3 | Meilleure référence (souvent un spécialiste) |
|---|---|---|---|
| MAESTRO v3 (piano) | 96,98 | 94,86 | 97,44 (spécialiste) ; Transkun V2 ≈ 98,3 ⚠️ (doc 01) |
| MAPS (piano, non vu à l'entraînement) | 87,88 | 80,62 | 88,40 |
| Slakh, multi F1 (onset + offset + instrument) | 73,98 | 57,69 | 62,0 |
| Slakh, piano dans le mix | 88,84 | 70,87 | 85,4 |
| GuitarSet (guitare seule) | 91,65 | 89,10 | 91,10 |
| URMP, multi F1 (ensemble) | 67,22 | 58,71 | 59,0 |
| MusicNet EM, cordes / vents | 91,3 / 83,5 | — | 80,0 / 85,5 |
| MIR-ST500 (chant) | 70,59 | 3,62 | **78,50 (spécialiste)** |
| ENST, batterie | 88,8 | 77,8 | 84,5 |

**MuScriptor 1,3 Md comparé à YourMT3+ sur de l'audio réel, tableau 2 ✅** (format onset / frame / multi F1) :

| Jeu de test | YourMT3+ | MuScriptor |
|---|---|---|
| RWC-Pop | 36,1 / 51,6 / 19,1 | 46,1 / 61,2 / 25,6 |
| RWC-Jazz | 52,9 / 57,2 / 26,4 | 59,4 / 62,7 / 31,8 |
| RWC-Classique | 71,7 / 71,3 / 40,5 | 67,7 / 70,5 / 36,0 |
| Bach10 (quatuor) | 59,8 / 66,0 / 26,4 | 43,1 / 85,0 / 34,7 |
| Dagstuhl ChoirSet (chœur) | 22,3 / 51,0 / 2,6 | 14,4 / 80,7 / 11,5 |

Sur son propre jeu de test (372 morceaux), MuScriptor fait 60,4 en onset et 48,2 en multi F1, contre 21,9 en multi F1 pour YourMT3+ ✅. **Aucun chiffre MAESTRO, Slakh ou GuitarSet n'est publié** pour MuScriptor.

**AMT Challenge 2025** (76 extraits synthétiques FluidSynth, 8 instruments) : MIROS 0,600, YourMT3+ 0,594, MT3 0,393 ✅.

**Lecture.**
- **Écart sur le piano** : environ −1,3 pt d'onset sur MAESTRO par rapport au spécialiste, et un écart plus net en offset et vélocité (doc 01 §3.5). Le piano reste « bon », mais un peu moins.
- **Le vrai mur est l'audio réel mixé** : de 20 à 35 en multi F1, ce qui ne suffit pas pour une partition publiable.
- **Sur le chant, le spécialiste gagne encore** (78,5 contre 70,6).
- **Sur la guitare seule, le généraliste égale les spécialistes** au niveau des notes, mais il ne donne ni corde ni case.

## 2. MIDI / audio → partition multi-instrument : maturité
| Besoin | Ce qui existe | Maturité |
|---|---|---|
| Partition d'ensemble (quatuor, groupe) depuis du MIDI multi-pistes | Quantification music21 / MuseScore (MuScriptor exporte en MusicXML/PDF via MuseScore 4) ; MIDI2ScoreTransformer et DuET sont **piano seulement** | **Faible** : rythme et mesure bruts, ni voix ni orthographe soignées |
| Audio → partition de bout en bout | Rubato (piano 2 portées, 05/2026) ; SheetSage-A2S (2026, audio→partition, ACM MM) ❓ portée exacte ; MulTTiPop (jeu de données pop multi-pistes, 07/2026) | Recherche ; rien de prêt pour l'ensemble |
| Guitare → tablature | **Fretting-Transformer** (2025, MIDI→tab, T5) ; TART (2025, audio→tab avec techniques de jeu) ; Riley et al. 2024 (modèle piano haute résolution adapté à la guitare) ; GAPS (guitare classique) ; séparation par corde (Bastas, TASLP 2025) | **Moyenne** : briques publiées, licences des poids ❓ ; métriques non homogènes |
| Lead sheet (mélodie + accords) | **SheetSage2** (m-a-p, 2026, 57 M params sur MERT-v2) : ABC, MIDI séparés, PDF ; accords maj/min F1 90,1 ; mélodie vocale RWC-Pop F1 82,5 ✅ | **Bonne**, mais **poids CC BY-NC 4.0** |
| Chant → notes | ROSVOT (ACL 2024, code public) ; Mel-RoFormer (ByteDance 2024 : séparation puis transcription, SOTA revendiqué) ; SongTrans | Moyenne-bonne sur la voix séparée ; partition non traitée |

## 3. Spécialistes meilleurs que le généraliste ?
| Instrument | Meilleur choix | Meilleur que le multi-instrument ? |
|---|---|---|
| Chant / mélodie | SheetSage2 (lead sheet), ou Mel-RoFormer / ROSVOT sur voix séparée | **Oui** (MIR-ST500 : 78,5 contre 70,6) |
| Lead sheet avec accords | SheetSage2 | **Oui, sans concurrent** : les généralistes ne sortent pas d'accords |
| Guitare + tab | audio→notes (YourMT3+ ou Riley et al.), puis Fretting-Transformer pour corde et case | Notes : à égalité. **Tablature : seul le spécialiste la fournit** |
| Violon / instrument monodique | Basic Pitch ou un modèle monodique (pitch bend, vibrato) ; YourMT3+ sur les cordes MusicNet = 91 | À égalité ; le problème est surtout la partition (articulations, vibrato) ❓ |
| Piano | **Transkun V2 + DuET (inchangé)** | **Oui, clairement** |

## 4. Recommandation pour piano2score

**Architecture : routeur, puis spécialistes, chacun avec sa sortie partition.**
```
audio ─► classif. instrumentation (tags ; ex. conditionnement MuScriptor, ou classifieur léger)
        ├─ piano solo ───────────► Transkun → DuET → Verovio          (inchangé)
        ├─ chanson (voix+accomp.) ► SheetSage2-like → lead sheet (+ option piano-accomp. via séparation → Transkun)
        ├─ guitare solo ─────────► notes → Fretting-Transformer → tab + portée (Verovio gère la tablature)
        ├─ monodique (violon…) ──► transcription mono → quantif. → portée unique
        └─ ensemble / autre ─────► MuScriptor/YourMT3+ → quantif. MuseScore → « brouillon », étiqueté comme tel
```
- **Pourquoi pas un généraliste unique** : on perdrait environ 1 à 2 pts d'onset et davantage en offset, vélocité et pédale sur le piano. Surtout, on perdrait DuET, qui est notre avantage de partition (métriques 1 et 2). Pour les autres instruments, le généraliste ne donne ni tablature ni accords, et il est faible sur l'audio réel mixé.
- **Séparation puis spécialistes** : utile pour la **voix** (Mel-RoFormer / Demucs) et pour extraire un piano d'accompagnement. Elle est inutile pour un ensemble acoustique, car les séparateurs à 4 stems ne séparent ni les cordes ni les bois.
- **Licences (bloquant commercial, comme pour le piano)** : MuScriptor et SheetSage2 sont en NC ; YourMT3+ est en GPL ; Basic Pitch et Demucs sont permissifs mais moyens. Chaque spécialiste demandera un accord avec les auteurs ou un réentraînement.

**Priorités et effort (estimations ⚠️, une personne ML) :**

| # | Fonction | Valeur utilisateur | Effort prototype | Risque principal |
|---|---|---|---|---|
| 1 | Lead sheet (chanson → mélodie + accords) | Très forte (pop, chanteurs, pianistes accompagnateurs) | 1–2 semaines (SheetSage2 + Verovio) | Licence NC |
| 2 | Guitare → tablature | Très forte (gros marché, concurrence Klangio Guitar2Tabs) | 3–5 semaines | Guitare électrique avec effets ; licences ❓ |
| 3 | Instrument monodique (violon, flûte, voix seule) | Moyenne | 1–2 semaines | Rythme expressif |
| 4 | Ensemble / groupe multi-portées | Moyenne, et « wow » en démo | Prototype brouillon : 1 semaine (MuScriptor + MuseScore) ; qualité produit : **des mois de R&D** (pas d'équivalent DuET) | Qualité multi F1 de 20 à 35 sur audio réel |

**Quand :** rien avant que la V1 piano tienne les métriques 1 à 3. Le seul travail utile tout de suite est **d'abstraire le pipeline** (interface `transcriber` / `scorer` par instrument, MusicXML multi-portées en sortie) pour que l'ajout d'un spécialiste ne casse rien. On peut aussi garder un prototype MuScriptor en démo interne (usage NC).

## 5. Sources
- YourMT3+ : https://arxiv.org/abs/2407.04822 — https://arxiv.org/html/2407.04822 (tableaux 2 et 14) — https://github.com/mimbres/YourMT3
- MT3 : https://arxiv.org/abs/2111.03017
- MuScriptor : https://arxiv.org/abs/2607.08168 — https://arxiv.org/html/2607.08168 (tableau 2) — https://huggingface.co/MuScriptor/muscriptor-large
- AMT Challenge 2025 : https://arxiv.org/html/2603.27528v1
- Basic Pitch : https://github.com/spotify/basic-pitch — Harmonica : arXiv 2609.04640 (via doc 01, non relu)
- SheetSage2 : https://huggingface.co/m-a-p/SheetSage2 — https://arxiv.org/pdf/2610.05336 — SheetSage (2022) : https://arxiv.org/abs/2212.01884 — SheetSage-A2S : https://www.alphaxiv.org/abs/2608.06165
- Rubato : https://arxiv.org/html/2605.24291 — MulTTiPop : https://arxiv.org/abs/2607.08756 — Dual Evaluation : https://arxiv.org/pdf/2608.04511
- Guitare : Fretting-Transformer https://arxiv.org/html/2506.14223v1 — TART https://arxiv.org/html/2510.02597v1 — Riley et al. https://arxiv.org/abs/2402.15258 — GAPS https://arxiv.org/abs/2408.08653 — SynthTab https://arxiv.org/abs/2309.09085 — Bastas et al. (TASLP 2025) https://robotics.ntua.gr/wp-content/uploads/sites/2/2025_Bastas_Deep-Guitar-StringSeparation-TablatureTranscription_TASLP_final.pdf
- Chant : ROSVOT https://arxiv.org/abs/2405.09940 — https://github.com/RickyL-2000/ROSVOT — Mel-RoFormer https://arxiv.org/abs/2409.04702 — SongTrans https://arxiv.org/abs/2409.14619
- Séparation : Demucs https://github.com/facebookresearch/demucs — BS-RoFormer, comparatif SDR : https://arxiv.org/html/2603.09187v1

**Non vérifié :** les licences des poids de YourMT3+, Fretting-Transformer, TART et des poids BS-RoFormer communautaires ; la vitesse CPU de MuScriptor et SheetSage2 ; la portée exacte de SheetSage-A2S ; le chiffre Transkun 98,3 (repris du doc 01) ; les estimations d'effort.
