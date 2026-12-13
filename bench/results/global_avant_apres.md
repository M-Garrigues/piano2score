# Analyse globale (mesure et armure) : avant / après par pièce

Généré par `bench/global_eval.py report` à partir de `global_eval.csv`. « avant » = chaîne par défaut (option désactivée), « après » = `--global-analysis`, **mêmes entrées**. `keycfg` = configuration d'armure des auteurs de DuET (key_switch=20, key_model_cost=0,025). Mesures : nombre (référence) ; armure : quintes dominantes (référence) ; accord d'armure = part des mesures à la bonne armure.

## B30 — Banc B, 12 extraits de 30 s (MIDI Transkun + audio), œuvres vues par DuET sauf op. 14/2

| Extrait | OMR-NED avant → après | MV2H avant → après | Mesures (réf.) | Chiffrage (réf.) | Armure (réf.) | Accord d'armure | Action globale | Surcoût (s) |
|---|---|---|---|---|---|---|---|---|
| B01_Bach_Prelude_bwv_862 | 0,085 → 0,085 | 0,975 → 0,975 | 18 (18) | 3/4 (3/4) | -4 (-4) | 1,00 → 1,00 | – | -14,7 |
| B02_Bach_Fugue_bwv_858 | 0,211 → 0,211 | 0,899 → 0,899 | 7 (7) | 4/4 (4/4) | 6 (6) | 1,00 → 1,00 | – | -1,7 |
| B03_Beethoven_Piano_Sonatas_5-1 | 0,795 → 0,596 | 0,820 → 0,887 | 14 → 30 (28) | 4/4 → 3/4 (3/4) | -3 (-3) | 1,00 → 1,00 | redecode-ok | 11,9 |
| B04_Beethoven_Piano_Sonatas_10-1 | 0,402 → 0,402 | 0,897 → 0,897 | 22 (22) | 2/4 (2/4) | 1 (1) | 1,00 → 1,00 | – | -3,6 |
| B05_Beethoven_Piano_Sonatas_16-1 | 0,138 → 0,138 | 0,982 → 0,982 | 36 (36) | 2/4 (2/4) | 1 (1) | 1,00 → 1,00 | – | -3,3 |
| B06_Chopin_Etudes_op_10_12 | 0,504 → 0,504 | 0,880 → 0,880 | 16 (16) | 4/4 (4/4) | -3 (-3) | 1,00 → 1,00 | – | -1,2 |
| B07_Chopin_Polonaises_53 | 0,151 → 0,151 | 0,985 → 0,985 | 16 (16) | 3/4 (3/4) | -4 (-4) | 1,00 → 1,00 | – | -6,5 |
| B08_Debussy_Pour_le_Piano_1 | 0,439 → 0,439 | 0,862 → 0,862 | 25 (25) | 3/4 (3/4) | 0 (0) | 1,00 → 1,00 | – | -5,2 |
| B09_Liszt_Concert_Etude_S145_2 | 0,564 → 0,394 | – → – | 34 → 29 (29) | 6/8 (6/8) | 3 (3) | 1,00 → 1,00 | changements-gardés | -6,5 |
| B10_Rachmaninoff_Preludes_op_23_6 | 0,693 → 0,693 | 0,892 → 0,892 | 9 (9) | 4/4 (4/4) | -3 (-3) | 1,00 → 1,00 | – | -2,9 |
| B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 0,846 → 0,846 | 0,794 → 0,794 | 19 (19) | 3/4 (3/4) | 5 (-4) | 0,00 → 0,00 | – | -1,9 |
| B12_Schumann_Toccata | 0,185 → 0,185 | 0,918 → 0,918 | 30 (30) | 2/4 (2/4) | 0 (0) | 1,00 → 1,00 | – | -5,1 |

| Variante | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MV2H métrique ↑ | MV2H harmonie ↑ | Chiffrage juste | Armure juste | Mesures ±10 % | Accord d'armure | Temps partition (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 12 | 0,418 | 0,394 | 0,900 (11) | 0,815 | 0,907 | 11/12 | 11/12 | 10/12 | 0,92 | 25,8 |
| global | 12 | 0,387 | 0,361 | 0,906 (11) | 0,845 | 0,907 | 12/12 | 11/12 | 12/12 | 0,92 | 22,4 |
| keycfg | 12 | 0,419 | 0,395 | 0,891 (11) | 0,815 | 0,862 | 11/12 | 10/12 | 10/12 | 0,83 | 17,1 |
| global_keycfg | 12 | 0,388 | 0,362 | 0,897 (11) | 0,845 | 0,862 | 12/12 | 10/12 | 12/12 | 0,83 | 22,2 |

## Lpropre — Extraits longs (64–120 s), œuvres du test de DuET (propres), MIDI de référence + audio

| Extrait | OMR-NED avant → après | MV2H avant → après | Mesures (réf.) | Chiffrage (réf.) | Armure (réf.) | Accord d'armure | Action globale | Surcoût (s) |
|---|---|---|---|---|---|---|---|---|
| P01_Beethoven_Piano_Sonatas_10-1 | 0,369 → 0,369 | 0,900 → 0,900 | 63 (62) | 2/4 (2/4) | 1 (1) | 1,00 → 1,00 | – | -8,6 |
| P02_Schubert_Impromptu_op.90_D.899_1 | 0,116 → 0,116 | 0,981 → 0,981 | 35 (35) | 4/4 (4/4) | -3 (-3) | 1,00 → 1,00 | – | -4,9 |
| P04_Rachmaninoff_Preludes_op_23_4 | 0,838 → 0,838 | 0,756 → 0,756 | 29 (28) | 4/4 (3/4) | 2 (2) | 1,00 → 1,00 | – | -2,0 |
| P05_Bach_Fugue_bwv_846 | 0,888 → 0,888 | 0,848 → 0,848 | 21 (20) | 4/4 (4/4) | 0 (0) | 1,00 → 1,00 | – | -3,5 |
| P06_Chopin_Ballades_1 | 0,877 → 0,877 | 0,790 → 0,790 | 49 (30) | 2/4 (6/4) | -2 (-2) | 1,00 → 1,00 | – | 5,2 |
| P07_Haydn_Keyboard_Sonatas_31-1 | 0,234 → 0,234 | 0,931 → 0,931 | 34 (34) | 4/4 (4/4) | 4 (4) | 0,94 → 0,94 | – | 5,8 |
| P08_Liszt_Annees_de_pelerinage_2_1_Gondoliera | 0,963 → 0,963 | 0,808 → 0,808 | 7 (14) | 12/8 (6/8) | 2 (3) | 0,00 → 0,00 | – | -1,6 |
| P09_Mozart_Piano_Sonatas_12-1 | 0,231 → 0,231 | 0,773 → 0,773 | 83 (83) | 3/4 (3/4) | -3 (-1) | 0,00 → 0,00 | – | 0,6 |
| P10_Schumann_Arabeske | 0,705 → 0,705 | 0,646 → 0,646 | 28 (15) | 2/8 (2/4) | -1 (0) | 0,00 → 0,00 | – | -2,5 |
| P11_Scriabin_Etudes_op_8_11 | 0,771 → 0,771 | 0,761 → 0,761 | 37 (17) | 3/4 (3/4) | -5 (-5) | 1,00 → 1,00 | – | -1,1 |

| Variante | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MV2H métrique ↑ | MV2H harmonie ↑ | Chiffrage juste | Armure juste | Mesures ±10 % | Accord d'armure | Temps partition (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 10 | 0,599 | 0,573 | 0,820 (10) | 0,652 | 0,799 | 6/10 | 7/10 | 6/10 | 0,69 | 42,9 |
| global | 10 | 0,599 | 0,573 | 0,820 (10) | 0,652 | 0,799 | 6/10 | 7/10 | 6/10 | 0,69 | 41,6 |
| keycfg | 10 | 0,596 | 0,570 | 0,849 (10) | 0,652 | 0,948 | 6/10 | 9/10 | 6/10 | 0,89 | 36,0 |
| global_keycfg | 10 | 0,599 | 0,573 | 0,829 (10) | 0,652 | 0,848 | 6/10 | 8/10 | 6/10 | 0,79 | 40,6 |

## Lvu — Extraits longs (≈ 100 s), 12 œuvres du banc B (vues par DuET), MIDI de référence + audio

| Extrait | OMR-NED avant → après | MV2H avant → après | Mesures (réf.) | Chiffrage (réf.) | Armure (réf.) | Accord d'armure | Action globale | Surcoût (s) |
|---|---|---|---|---|---|---|---|---|
| LB01_Bach_Prelude_bwv_862 | 0,090 → 0,090 | 0,976 → 0,976 | 43 (43) | 3/4 (3/4) | -4 (-4) | 1,00 → 1,00 | – | -1,5 |
| LB02_Bach_Fugue_bwv_858 | 0,828 → 0,828 | 0,822 → 0,822 | 26 (25) | 4/4 (4/4) | -5 (6) | 0,00 → 0,00 | – | 6,6 |
| LB03_Beethoven_Piano_Sonatas_5-1 | 0,689 → 0,483 | 0,916 → – | 73 → 106 (104) | 4/4 → 3/4 (3/4) | -3 (-3) | 1,00 → 1,00 | redecode-ok | 47,3 |
| LB04_Beethoven_Piano_Sonatas_10-1 | 0,369 → 0,369 | 0,900 → 0,900 | 63 (62) | 2/4 (2/4) | 1 (1) | 1,00 → 1,00 | – | 4,6 |
| LB05_Beethoven_Piano_Sonatas_16-1 | 0,166 → 0,166 | 0,964 → 0,964 | 115 (115) | 2/4 (2/4) | 1 (1) | 0,56 → 0,56 | – | -5,7 |
| LB06_Chopin_Etudes_op_10_12 | 0,434 → 0,434 | 0,918 → 0,918 | 55 (55) | 4/4 (4/4) | -3 (-3) | 1,00 → 1,00 | – | -5,9 |
| LB07_Chopin_Polonaises_53 | 0,331 → 0,331 | 0,909 → 0,909 | 48 (47) | 3/4 (3/4) | -4 (-4) | 1,00 → 1,00 | – | -1,2 |
| LB08_Debussy_Pour_le_Piano_1 | – → – | 0,831 → 0,831 | 71 (86) | 3/4 (3/4) | 0 (0) | 1,00 → 1,00 | – | -5,5 |
| LB09_Liszt_Concert_Etude_S145_2 | – → – | – → – | 102 (107) | 6/8 (6/8) | 3 (3) | 0,57 → 0,57 | – | -3,9 |
| LB10_Rachmaninoff_Preludes_op_23_6 | 0,882 → 0,882 | 0,806 → 0,806 | 54 (27) | 4/4 (4/4) | -3 (-3) | 1,00 → 1,00 | – | -13,0 |
| LB11_Schubert_Impromptu_op.90_D.899_4_no_repeat | – → 0,522 | 0,776 → 0,776 | 67 (67) | 3/4 (3/4) | 5 → -4 (-4) | 0,00 → 0,57 | – | -6,9 |
| LB12_Schumann_Toccata | – → – | 0,914 → 0,914 | 98 (97) | 2/4 (2/4) | 0 (0) | 1,00 → 1,00 | – | -24,4 |

| Variante | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MV2H métrique ↑ | MV2H harmonie ↑ | Chiffrage juste | Armure juste | Mesures ±10 % | Accord d'armure | Temps partition (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 12 | 0,474 | 0,444 | 0,885 (11) | 0,794 | 0,863 | 11/12 | 10/12 | 9/12 | 0,76 | 77,2 |
| global | 12 | 0,456 | 0,419 | 0,882 (10) | 0,794 | 0,850 | 12/12 | 11/12 | 10/12 | 0,81 | 76,4 |

## Lentier — Pièce entière (Schubert D899/4, 274 mesures, 400 s), MIDI de référence + audio

| Extrait | OMR-NED avant → après | MV2H avant → après | Mesures (réf.) | Chiffrage (réf.) | Armure (réf.) | Accord d'armure | Action globale | Surcoût (s) |
|---|---|---|---|---|---|---|---|---|
| E_Schubert_Impromptu_op.90_D.899_4_no_repeat | – → – | 0,775 → 0,775 | 274 (274) | 3/4 (3/4) | 3 → -4 (-4) | 0,27 → 0,68 | – | -12,1 |

| Variante | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MV2H métrique ↑ | MV2H harmonie ↑ | Chiffrage juste | Armure juste | Mesures ±10 % | Accord d'armure | Temps partition (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 1 | – | – | 0,775 (1) | 0,988 | 0,000 | 1/1 | 0/1 | 1/1 | 0,27 | 248,3 |
| global | 1 | – | – | 0,775 (1) | 0,988 | 0,000 | 1/1 | 1/1 | 1/1 | 0,68 | 236,2 |
| keycfg | 1 | – | – | 0,775 (1) | 0,988 | 0,000 | 1/1 | 0/1 | 1/1 | 0,27 | 225,4 |
| global_keycfg | 1 | – | – | 0,775 (1) | 0,988 | 0,000 | 1/1 | 1/1 | 1/1 | 0,68 | 237,8 |

