# Banc B — avant / après (mesure et armure), généré par bench/compare_v2.py

`p2s_v1` : sorties du banc v1 (chaîne du commit cfb4bef, avant les règles de gravure ; conservées dans data/bench_runs/p2s_v1). `p2s_base` (« avant » des tableaux par extrait) : chaîne actuelle avec `meter`, `modulation` et `enharmonic` désactivées, soit le commit 8f1d586, sur le même MIDI de jeu que `p2s`. `p2s` : chaîne actuelle (Beat This! + règles `meter`, `modulation`, `enharmonic`). `p2s_sans_<règle>` : chaîne actuelle, une règle désactivée, même MIDI de jeu que `p2s`. MV2H : moyenne sur les extraits où il a abouti (Liszt exclu, délai DTW).

## Moyennes

| Système | Niveau | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MV2H métrique ↑ | MV2H harmonie ↑ | Chiffrage juste | Armure juste | Mesures ±10 % | Vérifs /10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| p2s_v1 | audio | 12 | 0,550 | 0,523 | 0,862 | 0,719 | 0,815 | 10/12 | 8/12 | 8/12 | 9,08 |
| p2s_base | audio | 12 | 0,541 | 0,523 | 0,862 | 0,719 | 0,815 | 10/12 | 8/12 | 8/12 | 9,08 |
| p2s | audio | 12 | 0,418 | 0,394 | 0,900 | 0,815 | 0,907 | 11/12 | 11/12 | 10/12 | 9,67 |
| p2s_sans_meter | audio | 12 | 0,524 | 0,509 | 0,881 | 0,719 | 0,906 | 10/12 | 11/12 | 8/12 | 9,42 |
| p2s_sans_modulation | audio | 12 | 0,437 | 0,414 | 0,882 | 0,815 | 0,816 | 11/12 | 9/12 | 10/12 | 9,42 |
| p2s_sans_enharmonic | audio | 12 | 0,473 | 0,454 | 0,900 | 0,815 | 0,907 | 11/12 | 10/12 | 10/12 | 9,58 |
| p2s_v1 | midi_ref | 12 | 0,550 | 0,524 | 0,858 | 0,742 | 0,770 | 10/12 | 7/12 | 8/12 | 8,92 |
| p2s_base | midi_ref | 12 | 0,542 | 0,525 | 0,858 | 0,742 | 0,770 | 10/12 | 7/12 | 8/12 | 8,92 |
| p2s | midi_ref | 12 | 0,525 | 0,509 | 0,876 | 0,742 | 0,861 | 10/12 | 10/12 | 8/12 | 9,25 |

## Par extrait — chaîne complète depuis l'audio (niveau ii)

| Extrait | OMR-NED avant | après | MV2H avant | après | Mesures avant | après | réf. | Chiffrage avant | après | réf. | Armure avant | après | réf. | Points `meter` (haute) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bach_Prelude_bwv_862 | 0,095 | 0,085 | 0,975 | 0,975 | 18 | 18 | 18 | 3/4 | 3/4 | 3/4 | -3 | -4 | -4 | 0 (0) |
| Bach_Fugue_bwv_858 | 0,811 | 0,211 | 0,801 | 0,899 | 14 | 7 | 7 | 4/4 | 4/4 | 4/4 | -6 | 6 | 6 | 2 (1) |
| Beethoven_Piano_Sonatas_5-1 | 0,795 | 0,795 | 0,820 | 0,820 | 14 | 14 | 28 | 4/4 | 4/4 | 3/4 | -3 | -3 | -3 | 2 (0) |
| Beethoven_Piano_Sonatas_10-1 | 0,883 | 0,402 | 0,843 | 0,897 | 23 | 22 | 22 | 4/4 | 2/4 | 2/4 | 1 | 1 | 1 | 2 (1) |
| Beethoven_Piano_Sonatas_16-1 | 0,138 | 0,138 | 0,982 | 0,982 | 36 | 36 | 36 | 2/4 | 2/4 | 2/4 | 1 | 1 | 1 | 0 (0) |
| Chopin_Etudes_op_10_12 | 0,504 | 0,504 | 0,880 | 0,880 | 16 | 16 | 16 | 4/4 | 4/4 | 4/4 | -3 | -3 | -3 | 0 (0) |
| Chopin_Polonaises_53 | 0,382 | 0,151 | 0,785 | 0,985 | 16 | 16 | 16 | 3/4 | 3/4 | 3/4 | 5 | -4 | -4 | 2 (0) |
| Debussy_Pour_le_Piano_1 | 0,439 | 0,439 | 0,862 | 0,862 | 25 | 25 | 25 | 3/4 | 3/4 | 3/4 | 0 | 0 | 0 | 0 (0) |
| Liszt_Concert_Etude_S145_2 | 0,564 | 0,564 | – | – | 34 | 34 | 29 | 6/8 | 6/8 | 6/8 | 3 | 3 | 3 | 0 (0) |
| Rachmaninoff_Preludes_op_23_6 | 0,869 | 0,693 | 0,828 | 0,892 | 19 | 9 | 9 | 4/4 | 4/4 | 4/4 | -3 | -3 | -3 | 2 (1) |
| Schubert_Impromptu_op.90_D.899_4_n | 0,846 | 0,846 | 0,794 | 0,794 | 19 | 19 | 19 | 3/4 | 3/4 | 3/4 | 5 | 5 | -4 | 0 (0) |
| Schumann_Toccata | 0,171 | 0,185 | 0,918 | 0,918 | 30 | 30 | 30 | 2/4 | 2/4 | 2/4 | 0 | 0 | 0 | 0 (0) |

## Par extrait — depuis le MIDI de jeu de référence (niveau i, sans audio)

| Extrait | OMR-NED avant | après | MV2H avant | après | Mesures avant | après | réf. | Chiffrage avant | après | réf. | Armure avant | après | réf. | Points `meter` (haute) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bach_Prelude_bwv_862 | 0,093 | 0,083 | 0,976 | 0,976 | 18 | 18 | 18 | 3/4 | 3/4 | 3/4 | -3 | -4 | -4 | 0 (0) |
| Bach_Fugue_bwv_858 | 0,810 | 0,834 | 0,801 | 0,801 | 14 | 14 | 7 | 4/4 | 4/4 | 4/4 | -6 | 6 | 6 | 0 (0) |
| Beethoven_Piano_Sonatas_5-1 | 0,738 | 0,738 | 0,905 | 0,905 | 19 | 19 | 28 | 4/4 | 4/4 | 3/4 | -3 | -3 | -3 | 2 (0) |
| Beethoven_Piano_Sonatas_10-1 | 0,878 | 0,878 | 0,732 | 0,732 | 22 | 22 | 22 | 4/4 | 4/4 | 2/4 | 2 | 2 | 1 | 2 (0) |
| Beethoven_Piano_Sonatas_16-1 | 0,128 | 0,128 | 0,985 | 0,985 | 36 | 36 | 36 | 2/4 | 2/4 | 2/4 | 1 | 1 | 1 | 0 (0) |
| Chopin_Etudes_op_10_12 | 0,510 | 0,510 | 0,880 | 0,880 | 16 | 16 | 16 | 4/4 | 4/4 | 4/4 | -3 | -3 | -3 | 1 (0) |
| Chopin_Polonaises_53 | 0,384 | 0,146 | 0,786 | 0,986 | 16 | 16 | 16 | 3/4 | 3/4 | 3/4 | 5 | -4 | -4 | 0 (0) |
| Debussy_Pour_le_Piano_1 | 0,424 | 0,424 | 0,866 | 0,866 | 25 | 25 | 25 | 3/4 | 3/4 | 3/4 | 0 | 0 | 0 | 0 (0) |
| Liszt_Concert_Etude_S145_2 | 0,664 | 0,664 | – | – | 34 | 34 | 29 | 6/8 | 6/8 | 6/8 | 3 | 3 | 3 | 0 (0) |
| Rachmaninoff_Preludes_op_23_6 | 0,865 | 0,865 | 0,791 | 0,791 | 19 | 19 | 9 | 4/4 | 4/4 | 4/4 | -3 | -3 | -3 | 1 (0) |
| Schubert_Impromptu_op.90_D.899_4_n | 0,848 | 0,848 | 0,798 | 0,798 | 19 | 19 | 19 | 3/4 | 3/4 | 3/4 | 5 | 5 | -4 | 0 (0) |
| Schumann_Toccata | 0,167 | 0,180 | 0,919 | 0,919 | 30 | 30 | 30 | 2/4 | 2/4 | 2/4 | 0 | 0 | 0 | 1 (0) |

