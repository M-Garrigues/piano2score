# Rapport v5 — Orthographe des altérations et armure (PSE réimplémenté, règle `spelling`)

Date : 14/12/2026. Code : `src/piano2score/spelling.py` (nouveau), `pipeline.py`, `cli.py`, `polish.py`
(règle `spelling`, options `--pse-key`, `--key-authors`). Banc : `bench/spell_v5.py`, `bench/v5_runner.py`,
`bench/spell_v5_report.py`, `metrics.spelling` (nouveau). Tableaux par extrait : `spell_v5_avant_apres.md` ;
données : `spell_v5_eval.csv`. `P2S_THREADS=2`, `P2S_DUET_THREADS=1`, `P2S_BEAT_THREADS=2`.

## 1. PSE : code et licence

Le code des auteurs (gitlab.inria.fr/pse/pse) **n'est pas accessible** (redirection vers la connexion,
API 404) : licence **non vérifiable**, donc non libre en pratique ; le paquet PyPI `pse` est sans rapport.
L'algorithme publié (Bouquillard et Jacquemard, arXiv:2402.10247 et 2606.20198) est **réimplémenté** dans
`spelling.py` (≈ 450 lignes, sans dépendance) : table mesure × 30 tonalités (meilleure orthographe par
recherche en faisceau, coût = altérations écrites, puis notes hors gamme, puis doubles altérations / do♭ /
mi♯, puis ligne des quintes), tonalités candidates à 5 % du minimum, tonalités locales par Viterbi, armure
globale la plus proche des tonalités locales, seconde passe d'orthographe. Simplifications : pas de modes,
mineur harmonique seul, départage par la ligne des quintes. Post-traitement du MusicXML : hauteurs MIDI,
liaisons, accords, voix, portées et durées inchangés (vérifié sur les 80 sorties : 0 différence) ; une note
liée garde l'orthographe de la note prolongée ; < 2 s par extrait.

## 2. Résultats (mêmes entrées ; base = chaîne par défaut actuelle, mesure v4)

`base` = sorties de la chaîne par défaut (identiques à une relance, vérifié sur op. 14/2). `keycfg` = réglage
d'armure des auteurs de DuET (DuET relancé). `pse_notes` = notes ré-épelées, armure de DuET gardée ;
`pse` = armure globale PSE en plus. Orthographe = notes appariées à la référence (alignement des suites MIDI),
nom + altération identiques.

| Groupe | Variante | Armure juste | Orthographe | Orth. notes altérées | Erreurs | OMR-NED ↓ | MV2H ↑ | MV2H harmonie |
|---|---|---|---|---|---|---|---|---|
| **Non vues** (n = 14) | base | 11/14 | 97,98 % | 94,0 % | 113 | 0,591 | 0,840 | 0,856 |
| | keycfg | **13/14** | 98,12 % | 94,4 % | 105 | 0,589 | **0,861** | **0,962** |
| | **pse_notes** | 11/14 | 98,98 % | 96,9 % | 57 | 0,590 | 0,840 | 0,856 |
| | pse | 10/14 | **99,16 %** | **97,5 %** | **47** | 0,590 | 0,840 | 0,855 |
| | keycfg + pse_notes | **13/14** | 99,12 % | 97,4 % | 49 | **0,588** | **0,861** | **0,962** |
| **C2 réels** (n = 8) | base (= keycfg) | 7/8 | 96,34 % | 90,6 % | 52 | 0,432 | 0,855 | 0,921 |
| | pse_notes | 7/8 | 96,27 % | 90,3 % | 53 | 0,426 | 0,855 | 0,921 |
| | pse | **8/8** | 96,27 % | 90,3 % | 53 | **0,403** | **0,868** | **0,982** |
| **B vu** (n = 11, contrôle) | base | 10/11 | 92,19 % | 80,7 % | 280 | 0,389 | 0,905 ¹ | 0,899 ¹ |
| | keycfg | 9/11 | 92,19 % | 80,7 % | 280 | 0,390 | 0,895 ¹ | 0,849 ¹ |
| | pse_notes | 10/11 | 91,85 % | 80,3 % | 292 | 0,389 | 0,905 ¹ | 0,899 ¹ |
| | pse | 8/11 | 91,91 % | 80,4 % | 290 | 0,390 | 0,885 ¹ | 0,799 ¹ |

¹ n = 10 (MV2H échoue sur une sortie). MUSTER identique à 0,1 près dans toutes les variantes (15,1 / 15,6 /
10,4) : il ne regarde pas l'orthographe. `keycfg + pse` = `pse` (l'armure PSE remplace celle de DuET).

- **Orthographe** : sur les œuvres non vues, `pse_notes` divise les erreurs par 2 (113 → 57 ; Chopin
  Ballade 1 27 → 9, Scriabine op. 8/11 30 → 13, Liszt Gondoliera 12 → 0, Mozart K. 332 23 → 19) ; une
  seule pièce pire (Haydn 4 → 7). C2 : neutre (52 → 53 ; Mazurka 10 → 7, Prélude 14 26 → 24, mais
  *Doctor Gradus* 2 → 8). B vu : +4 % (280 → 292 ; Liszt S145/2 13 → 43 : mi♯ au lieu de fa♮ dans un
  passage chromatique, Chopin op. 10/12 3 → 9 ; mais Toccata 53 → 31, Polonaise 23 → 14). 171 des 280
  erreurs de B vu viennent de Schubert D899/4 (armure +5 au lieu de −4, non corrigée).
- **Armures à 5-7 altérations** (6 extraits : T02, P11, C2_13, C2_14, C2_17, BWV 858) : erreurs
  77 → 55 ; armure 5/6 → 6/6 avec `pse` (*La plus que lente* : sol♭ majeur −6 au lieu de −5).
- **Armure** : PSE estime l'armure de l'**extrait** par économie d'altérations et glisse d'une quinte
  quand l'extrait module (op. 14/2 → ré, Haydn → +5, D899/1 30 s → −2, BWV 862 → −3, op. 31/1 → 0) :
  10/14 et 8/11, contre 11/14 et 10/11 pour DuET. Seul gain : C2 8/8 (OMR-NED −0,029). Le réglage des
  auteurs reste le meilleur sur les non vues (13/14, MV2H harmonie +0,106) et perd BWV 862 (vu), comme en v3.

## 3. Réglages vus sur le banc (à signaler)

Faisceau 24, tolérance 5 %, coût de modulation 2 par quinte : fixés avant toute évaluation, non retouchés.
Deux corrections **après** avoir vu des pièces : (1) armure PSE à ±7 remplacée par l'équivalent à 5 (règle
`enharmonic` existante), après Scriabine (non vue : la♯ mineur choisi) ; (2) la convention fa♯ majeur /
mi♭ mineur à 6 altérations n'est appliquée qu'à égalité de coût, après *La plus que lente* (C2 : la
convention imposait +6 alors que PSE trouvait −6). Ni l'une ni l'autre ne touche la variante par défaut
(`pse_notes` garde l'armure de DuET), sauf l'orthographe de Scriabine via la tonalité locale.

## 4. Limites

- n petits (14, 8, 11), un seul passage ; l'alignement d'orthographe ignore les notes non appariées
  (ajouts / oublis de la transcription) ; la référence suit une édition (conventions variables).
- Pas de modes, mineur harmonique seul : passages chromatiques et emprunts (napolitaine, Liszt) restent
  difficiles, comme le disent les auteurs.
- Armure globale d'extrait, non de pièce : pour les mouvements entiers, `--global-analysis` reste l'outil.
- Les `<accidental>` sont recalculés (règle de la mesure, par portée et octave) : les altérations de
  précaution de DuET, rares, disparaissent.

## 5. Recommandation

- **`spelling` (notes) activé par défaut** : gain net sur les non vues (erreurs −50 %, notes altérées
  94,0 → 96,9 %), OMR-NED / MV2H / MUSTER inchangés partout, régression faible sur B vu (+12 erreurs sur
  3 600 notes) et nulle sur C2. Désactivation : `--disable-rules spelling`.
- **`--pse-key`** (armure PSE) : option, désactivée (−1 non vue, −2 B vu ; utile seulement sur C2).
- **`--key-authors`** : option, désactivée ; combinée à `spelling` c'est la meilleure variante sur les
  non vues (13/14, 99,12 %, MV2H 0,861) mais elle perd BWV 862 (vue). À rendre défaut si une
  évaluation plus large (ASAP sans fuite) confirme ; c'est le prochain pas.
