# Tableaux du banc d'essai (générés par bench/run.py report)

## Banc A — transcription des notes (MAESTRO v3 test, 10 × 60 s)

Moyenne par extrait (macro). Tolérances mir_eval standard : attaque ±50 ms ; fin max(50 ms, 20 % de la durée) ; durées prolongées par la pédale (CC64) des deux côtés.

| system | n | onset_P | onset_R | onset_F1 | onoff_F1 | onoffvel_F1 |
|---|---|---|---|---|---|---|
| p2s | 10 | 0,998 | 0,976 | 0,986 | 0,927 | 0,922 |
| rubato | 10 | 0,987 | 0,956 | 0,971 | 0,829 | 0,788 |

Détail par extrait :

| id | title | onoff_f1 p2s | onoff_f1 rubato | onoffvel_f1 p2s | onoffvel_f1 rubato | onset_f1 p2s | onset_f1 rubato |
|---|---|---|---|---|---|---|---|
| A01_Chopin | Polonaise Op. 44 | 0,879 | 0,813 | 0,875 | 0,765 | 0,986 | 0,959 |
| A02_Beethoven | Sonata Op. 31, No. 3 in E-flat Major | 0,964 | 0,920 | 0,962 | 0,882 | 0,993 | 0,988 |
| A03_Schubert | Wanderer Fantasy | 0,900 | 0,870 | 0,897 | 0,832 | 0,986 | 0,969 |
| A04_Liszt | Rem. of Don Juan | 0,878 | 0,753 | 0,862 | 0,682 | 0,941 | 0,885 |
| A05_Bach | Prelude and Fugue in B-Moll, No. 22 WTKII | 0,948 | 0,772 | 0,948 | 0,754 | 0,999 | 0,994 |
| A06_Scarlatti | Sonata, K239 | 0,940 | 0,864 | 0,935 | 0,831 | 0,997 | 0,996 |
| A07_Rachmaninoff | Etude-Tableaux, Opus 39 No. 8 in D Minor | 0,919 | 0,872 | 0,916 | 0,837 | 0,986 | 0,971 |
| A08_Debussy | Etude No. 7 "Study in Chromatic Steps" | 0,951 | 0,715 | 0,950 | 0,689 | 0,989 | 0,963 |
| A09_Mozart | Sonata in F Major, K280 | 0,951 | 0,895 | 0,946 | 0,829 | 0,992 | 0,988 |
| A10_Haydn | Sonata in D Major, Hob. XVI:24 | 0,938 | 0,811 | 0,924 | 0,783 | 0,995 | 0,993 |

## Banc B — partition (ASAP ∩ MAESTRO test, 12 œuvres, extraits ≈ 30 s coupés sur barre de mesure)

Niveaux : `audio` = chaîne complète depuis l'audio ; `midi_ref` = depuis le MIDI de jeu de référence (isole l'étape MIDI → partition). OMR-NED (musicdiff, tous symboles) : plus bas = mieux. MV2H (non aligné, DTW) : plus haut = mieux.

| system | level | n | OMR-NED↓ | OMR-NED notes↓ | MV2H↑ | multi-hauteur | voix | métrique | valeurs | harmonie | chiffrage ok | armure ok | vérifs réussies /10 | F1 attaques (MIDI) | n_attendus |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| naive_m21 | midi_ref | 12 | 0,959 | 0,953 | 0,455 | 0,810 | 0,374 | 0,085 | 0,790 | 0,214 | 3,000 | 2,000 | 2,833 | – | 12 |
| p2s | audio | 12 | 0,418 | 0,394 | 0,900 | 0,943 | 0,886 | 0,815 | 0,950 | 0,907 | 11,000 | 11,000 | 9,667 | 0,990 | 12 |
| p2s | midi_ref | 12 | 0,525 | 0,509 | 0,876 | 0,942 | 0,881 | 0,742 | 0,955 | 0,861 | 10,000 | 10,000 | 9,250 | – | 12 |
| p2s_base | audio | 12 | 0,541 | 0,523 | 0,862 | 0,942 | 0,885 | 0,719 | 0,951 | 0,815 | 10,000 | 8,000 | 9,083 | 0,990 | 12 |
| p2s_base | midi_ref | 12 | 0,542 | 0,525 | 0,858 | 0,942 | 0,881 | 0,742 | 0,955 | 0,770 | 10,000 | 7,000 | 8,917 | – | 12 |
| p2s_sans_enharmonic | audio | 12 | 0,473 | 0,454 | 0,900 | 0,943 | 0,886 | 0,815 | 0,950 | 0,907 | 11,000 | 10,000 | 9,583 | 0,990 | 12 |
| p2s_sans_meter | audio | 12 | 0,524 | 0,509 | 0,881 | 0,942 | 0,885 | 0,719 | 0,951 | 0,906 | 10,000 | 11,000 | 9,417 | 0,990 | 12 |
| p2s_sans_modulation | audio | 12 | 0,437 | 0,414 | 0,882 | 0,943 | 0,886 | 0,815 | 0,950 | 0,816 | 11,000 | 9,000 | 9,417 | 0,990 | 12 |
| p2s_v1 | audio | 12 | 0,550 | 0,523 | 0,862 | 0,942 | 0,885 | 0,719 | 0,951 | 0,815 | 10,000 | 8,000 | 9,083 | 0,990 | 12 |
| p2s_v1 | midi_ref | 12 | 0,550 | 0,524 | 0,858 | 0,942 | 0,881 | 0,742 | 0,955 | 0,770 | 10,000 | 7,000 | 8,917 | – | 12 |
| rubato | audio | 12 | 0,513 | 0,482 | 0,805 | 0,949 | 0,856 | 0,523 | 0,924 | 0,773 | 6,000 | 8,000 | 8,333 | 0,966 | 12 |

Part des vérifications de présentation réussies (moyenne sur les extraits) :

| system | level | chiffrage | armure | nb_mesures_±10% | deux_portées | n-olets≤réf+5pts | notes≤1/32≤réf+5pts | altérations_cohérentes | portée_plausible | accords_jouables | silences≤2×réf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| naive_m21 | midi_ref | 0,25 | 0,17 | 0,17 | 0,00 | 0,00 | 1,00 | 1,00 | 0,00 | 0,08 | 0,17 |
| p2s | audio | 0,92 | 0,92 | 0,83 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| p2s | midi_ref | 0,83 | 0,83 | 0,67 | 1,00 | 0,92 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| p2s_base | audio | 0,83 | 0,67 | 0,67 | 1,00 | 1,00 | 1,00 | 0,92 | 1,00 | 1,00 | 1,00 |
| p2s_base | midi_ref | 0,83 | 0,58 | 0,67 | 1,00 | 0,92 | 1,00 | 0,92 | 1,00 | 1,00 | 1,00 |
| p2s_sans_enharmonic | audio | 0,92 | 0,83 | 0,83 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| p2s_sans_meter | audio | 0,83 | 0,92 | 0,67 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| p2s_sans_modulation | audio | 0,92 | 0,75 | 0,83 | 1,00 | 1,00 | 1,00 | 0,92 | 1,00 | 1,00 | 1,00 |
| p2s_v1 | audio | 0,83 | 0,67 | 0,67 | 1,00 | 1,00 | 1,00 | 0,92 | 1,00 | 1,00 | 1,00 |
| p2s_v1 | midi_ref | 0,83 | 0,58 | 0,67 | 1,00 | 0,92 | 1,00 | 0,92 | 1,00 | 1,00 | 1,00 |
| rubato | audio | 0,50 | 0,67 | 0,25 | 1,00 | 1,00 | 1,00 | 0,92 | 1,00 | 1,00 | 1,00 |

Détail par extrait (OMR-NED et MV2H) :

| id | mv2h naive_m21 midi_ref | mv2h p2s audio | mv2h p2s midi_ref | mv2h p2s_base audio | mv2h p2s_base midi_ref | mv2h p2s_sans_enharmonic audio | mv2h p2s_sans_meter audio | mv2h p2s_sans_modulation audio | mv2h p2s_v1 audio | mv2h p2s_v1 midi_ref | mv2h rubato audio | omr_ned naive_m21 midi_ref | omr_ned p2s audio | omr_ned p2s midi_ref | omr_ned p2s_base audio | omr_ned p2s_base midi_ref | omr_ned p2s_sans_enharmonic audio | omr_ned p2s_sans_meter audio | omr_ned p2s_sans_modulation audio | omr_ned p2s_v1 audio | omr_ned p2s_v1 midi_ref | omr_ned rubato audio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B01_Bach_Prelude_bwv_862 | 0,458 | 0,975 | 0,976 | 0,975 | 0,976 | 0,975 | 0,975 | 0,975 | 0,975 | 0,976 | 0,970 | 0,944 | 0,085 | 0,083 | 0,095 | 0,093 | 0,085 | 0,085 | 0,095 | 0,110 | 0,106 | 0,098 |
| B02_Bach_Fugue_bwv_858 | 0,411 | 0,899 | 0,801 | 0,801 | 0,801 | 0,899 | 0,801 | 0,899 | 0,801 | 0,801 | 0,755 | 0,945 | 0,211 | 0,834 | 0,811 | 0,810 | 0,876 | 0,834 | 0,211 | 0,812 | 0,811 | 0,842 |
| B03_Beethoven_Piano_Sonatas_5-1 | 0,406 | 0,820 | 0,905 | 0,820 | 0,905 | 0,820 | 0,820 | 0,820 | 0,820 | 0,905 | 0,866 | 0,968 | 0,795 | 0,738 | 0,795 | 0,738 | 0,795 | 0,795 | 0,795 | 0,806 | 0,752 | 0,327 |
| B04_Beethoven_Piano_Sonatas_10-1 | 0,504 | 0,897 | 0,732 | 0,843 | 0,732 | 0,897 | 0,843 | 0,897 | 0,843 | 0,732 | 0,668 | 0,969 | 0,402 | 0,878 | 0,883 | 0,878 | 0,402 | 0,883 | 0,402 | 0,887 | 0,880 | 0,686 |
| B05_Beethoven_Piano_Sonatas_16-1 | – | 0,982 | 0,985 | 0,982 | 0,985 | 0,982 | 0,982 | 0,982 | 0,982 | 0,985 | 0,753 | 0,961 | 0,138 | 0,128 | 0,138 | 0,128 | 0,138 | 0,138 | 0,138 | 0,147 | 0,138 | 0,743 |
| B06_Chopin_Etudes_op_10_12 | – | 0,880 | 0,880 | 0,880 | 0,880 | 0,880 | 0,880 | 0,880 | 0,880 | 0,880 | 0,902 | 0,970 | 0,504 | 0,510 | 0,504 | 0,510 | 0,504 | 0,504 | 0,504 | 0,507 | 0,508 | 0,435 |
| B07_Chopin_Polonaises_53 | 0,410 | 0,985 | 0,986 | 0,785 | 0,786 | 0,985 | 0,985 | 0,785 | 0,785 | 0,786 | 0,618 | 0,939 | 0,151 | 0,146 | 0,382 | 0,384 | 0,151 | 0,151 | 0,382 | 0,395 | 0,392 | 0,651 |
| B08_Debussy_Pour_le_Piano_1 | – | 0,862 | 0,866 | 0,862 | 0,866 | 0,862 | 0,862 | 0,862 | 0,862 | 0,866 | 0,712 | 0,966 | 0,439 | 0,424 | 0,439 | 0,424 | 0,439 | 0,439 | 0,439 | 0,452 | 0,438 | 0,515 |
| B09_Liszt_Concert_Etude_S145_2 | – | – | – | – | – | – | – | – | – | – | – | 0,966 | 0,564 | 0,664 | 0,564 | 0,664 | 0,564 | 0,564 | 0,564 | 0,572 | 0,671 | 0,791 |
| B10_Rachmaninoff_Preludes_op_23_6 | 0,406 | 0,892 | 0,791 | 0,828 | 0,791 | 0,892 | 0,828 | 0,892 | 0,828 | 0,791 | 0,839 | 0,972 | 0,693 | 0,865 | 0,869 | 0,865 | 0,693 | 0,869 | 0,693 | 0,873 | 0,867 | 0,649 |
| B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | – | 0,794 | 0,798 | 0,794 | 0,798 | 0,794 | 0,794 | 0,794 | 0,794 | 0,798 | 0,871 | 0,965 | 0,846 | 0,848 | 0,846 | 0,848 | 0,846 | 0,846 | 0,846 | 0,852 | 0,854 | 0,173 |
| B12_Schumann_Toccata | 0,586 | 0,918 | 0,919 | 0,918 | 0,919 | 0,918 | 0,918 | 0,918 | 0,918 | 0,919 | 0,901 | 0,947 | 0,185 | 0,180 | 0,171 | 0,167 | 0,185 | 0,185 | 0,171 | 0,186 | 0,183 | 0,243 |

Détail présentation :

| system | level | id | n_measures | ref_measures | time_signature | ref_ts | key_sharps | ref_key | n_staves | tuplet_ratio | very_short_ratio | accidental_conflict_ratio | rests_per_measure | unplayable_chords | max_voices | checks_passed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| naive_m21 | midi_ref | B01_Bach_Prelude_bwv_862 | 16 | 18 | 4/4 | 3/4 | 0 | -4 | 1 | 0,407 | 0,023 | 0,000 | 7,000 | 34 | 4 | 2 |
| p2s | audio | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 10 |
| p2s | midi_ref | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 10 |
| p2s_base | audio | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -3 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 9 |
| p2s_base | midi_ref | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -3 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 9 |
| p2s_sans_enharmonic | audio | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 10 |
| p2s_sans_meter | audio | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 10 |
| p2s_sans_modulation | audio | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -3 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 9 |
| p2s_v1 | audio | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -3 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 9 |
| p2s_v1 | midi_ref | B01_Bach_Prelude_bwv_862 | 18 | 18 | 3/4 | 3/4 | -3 | -4 | 2 | 0,000 | 0,008 | 0,000 | 0,889 | 0 | 0 | 9 |
| rubato | audio | B01_Bach_Prelude_bwv_862 | 19 | 18 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,000 | 0,000 | 1,053 | 0 | 2 | 10 |
| naive_m21 | midi_ref | B02_Bach_Fugue_bwv_858 | 15 | 7 | 4/4 | 4/4 | 0 | 6 | 1 | 0,274 | 0,006 | 0,000 | 7,200 | 15 | 4 | 3 |
| p2s | audio | B02_Bach_Fugue_bwv_858 | 7 | 7 | 4/4 | 4/4 | 6 | 6 | 2 | 0,000 | 0,178 | 0,000 | 2,143 | 0 | 2 | 10 |
| p2s | midi_ref | B02_Bach_Fugue_bwv_858 | 14 | 7 | 4/4 | 4/4 | 6 | 6 | 2 | 0,000 | 0,000 | 0,000 | 1,714 | 0 | 2 | 9 |
| p2s_base | audio | B02_Bach_Fugue_bwv_858 | 14 | 7 | 4/4 | 4/4 | -6 | 6 | 2 | 0,000 | 0,000 | 0,000 | 1,786 | 0 | 2 | 8 |
| p2s_base | midi_ref | B02_Bach_Fugue_bwv_858 | 14 | 7 | 4/4 | 4/4 | -6 | 6 | 2 | 0,000 | 0,000 | 0,000 | 1,714 | 0 | 2 | 8 |
| p2s_sans_enharmonic | audio | B02_Bach_Fugue_bwv_858 | 7 | 7 | 4/4 | 4/4 | -6 | 6 | 2 | 0,000 | 0,178 | 0,000 | 2,143 | 0 | 2 | 9 |
| p2s_sans_meter | audio | B02_Bach_Fugue_bwv_858 | 14 | 7 | 4/4 | 4/4 | 6 | 6 | 2 | 0,000 | 0,000 | 0,000 | 1,786 | 0 | 2 | 9 |
| p2s_sans_modulation | audio | B02_Bach_Fugue_bwv_858 | 7 | 7 | 4/4 | 4/4 | 6 | 6 | 2 | 0,000 | 0,178 | 0,000 | 2,143 | 0 | 2 | 10 |
| p2s_v1 | audio | B02_Bach_Fugue_bwv_858 | 14 | 7 | 4/4 | 4/4 | -6 | 6 | 2 | 0,000 | 0,000 | 0,000 | 1,786 | 0 | 2 | 8 |
| p2s_v1 | midi_ref | B02_Bach_Fugue_bwv_858 | 14 | 7 | 4/4 | 4/4 | -6 | 6 | 2 | 0,000 | 0,000 | 0,000 | 1,714 | 0 | 2 | 8 |
| rubato | audio | B02_Bach_Fugue_bwv_858 | 15 | 7 | 2/2 | 4/4 | 5 | 6 | 2 | 0,000 | 0,000 | 0,000 | 1,467 | 0 | 2 | 7 |
| naive_m21 | midi_ref | B03_Beethoven_Piano_Sonatas_5-1 | 15 | 28 | 4/4 | 3/4 | 0 | -3 | 1 | 0,370 | 0,008 | 0,000 | 7,267 | 19 | 3 | 2 |
| p2s | audio | B03_Beethoven_Piano_Sonatas_5-1 | 14 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,000 | 2,500 | 0 | 0 | 8 |
| p2s | midi_ref | B03_Beethoven_Piano_Sonatas_5-1 | 19 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,203 | 0,000 | 0,000 | 2,053 | 0 | 0 | 7 |
| p2s_base | audio | B03_Beethoven_Piano_Sonatas_5-1 | 14 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,000 | 2,500 | 0 | 0 | 8 |
| p2s_base | midi_ref | B03_Beethoven_Piano_Sonatas_5-1 | 19 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,203 | 0,000 | 0,000 | 2,053 | 0 | 0 | 7 |
| p2s_sans_enharmonic | audio | B03_Beethoven_Piano_Sonatas_5-1 | 14 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,000 | 2,500 | 0 | 0 | 8 |
| p2s_sans_meter | audio | B03_Beethoven_Piano_Sonatas_5-1 | 14 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,000 | 2,500 | 0 | 0 | 8 |
| p2s_sans_modulation | audio | B03_Beethoven_Piano_Sonatas_5-1 | 14 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,000 | 2,500 | 0 | 0 | 8 |
| p2s_v1 | audio | B03_Beethoven_Piano_Sonatas_5-1 | 14 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,000 | 2,500 | 0 | 0 | 8 |
| p2s_v1 | midi_ref | B03_Beethoven_Piano_Sonatas_5-1 | 19 | 28 | 4/4 | 3/4 | -3 | -3 | 2 | 0,203 | 0,000 | 0,000 | 2,053 | 0 | 0 | 7 |
| rubato | audio | B03_Beethoven_Piano_Sonatas_5-1 | 29 | 28 | 3/4 | 3/4 | -3 | -3 | 2 | 0,138 | 0,000 | 0,005 | 1,793 | 0 | 0 | 10 |
| naive_m21 | midi_ref | B04_Beethoven_Piano_Sonatas_10-1 | 15 | 22 | 4/4 | 2/4 | 0 | 1 | 1 | 0,456 | 0,018 | 0,000 | 10,400 | 29 | 5 | 2 |
| p2s | audio | B04_Beethoven_Piano_Sonatas_10-1 | 22 | 22 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,073 | 0,000 | 0,682 | 0 | 0 | 10 |
| p2s | midi_ref | B04_Beethoven_Piano_Sonatas_10-1 | 22 | 22 | 4/4 | 2/4 | 2 | 1 | 2 | 0,000 | 0,008 | 0,000 | 0,955 | 0 | 0 | 8 |
| p2s_base | audio | B04_Beethoven_Piano_Sonatas_10-1 | 23 | 22 | 4/4 | 2/4 | 1 | 1 | 2 | 0,016 | 0,000 | 0,000 | 1,522 | 0 | 2 | 9 |
| p2s_base | midi_ref | B04_Beethoven_Piano_Sonatas_10-1 | 22 | 22 | 4/4 | 2/4 | 2 | 1 | 2 | 0,000 | 0,008 | 0,000 | 0,955 | 0 | 0 | 8 |
| p2s_sans_enharmonic | audio | B04_Beethoven_Piano_Sonatas_10-1 | 22 | 22 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,073 | 0,000 | 0,682 | 0 | 0 | 10 |
| p2s_sans_meter | audio | B04_Beethoven_Piano_Sonatas_10-1 | 23 | 22 | 4/4 | 2/4 | 1 | 1 | 2 | 0,016 | 0,000 | 0,000 | 1,522 | 0 | 2 | 9 |
| p2s_sans_modulation | audio | B04_Beethoven_Piano_Sonatas_10-1 | 22 | 22 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,073 | 0,000 | 0,682 | 0 | 0 | 10 |
| p2s_v1 | audio | B04_Beethoven_Piano_Sonatas_10-1 | 23 | 22 | 4/4 | 2/4 | 1 | 1 | 2 | 0,016 | 0,000 | 0,000 | 1,522 | 0 | 2 | 9 |
| p2s_v1 | midi_ref | B04_Beethoven_Piano_Sonatas_10-1 | 22 | 22 | 4/4 | 2/4 | 2 | 1 | 2 | 0,000 | 0,008 | 0,000 | 0,955 | 0 | 0 | 8 |
| rubato | audio | B04_Beethoven_Piano_Sonatas_10-1 | 13 | 22 | 4/4 | 2/4 | 0 | 1 | 2 | 0,000 | 0,033 | 0,000 | 1,308 | 0 | 0 | 7 |
| naive_m21 | midi_ref | B05_Beethoven_Piano_Sonatas_16-1 | 15 | 36 | 4/4 | 2/4 | 0 | 1 | 1 | 0,380 | 0,011 | 0,000 | 5,600 | 32 | 3 | 2 |
| p2s | audio | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,444 | 0 | 0 | 10 |
| p2s | midi_ref | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,472 | 0 | 0 | 10 |
| p2s_base | audio | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,444 | 0 | 0 | 10 |
| p2s_base | midi_ref | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,472 | 0 | 0 | 10 |
| p2s_sans_enharmonic | audio | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,444 | 0 | 0 | 10 |
| p2s_sans_meter | audio | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,444 | 0 | 0 | 10 |
| p2s_sans_modulation | audio | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,444 | 0 | 0 | 10 |
| p2s_v1 | audio | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,444 | 0 | 0 | 10 |
| p2s_v1 | midi_ref | B05_Beethoven_Piano_Sonatas_16-1 | 36 | 36 | 2/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,472 | 0 | 0 | 10 |
| rubato | audio | B05_Beethoven_Piano_Sonatas_16-1 | 20 | 36 | 4/4 | 2/4 | 1 | 1 | 2 | 0,000 | 0,000 | 0,000 | 2,100 | 0 | 0 | 8 |
| naive_m21 | midi_ref | B06_Chopin_Etudes_op_10_12 | 15 | 16 | 4/4 | 4/4 | 0 | -3 | 1 | 0,387 | 0,026 | 0,000 | 7,400 | 38 | 3 | 4 |
| p2s | audio | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,875 | 0 | 2 | 10 |
| p2s | midi_ref | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,688 | 0 | 2 | 10 |
| p2s_base | audio | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,875 | 0 | 2 | 10 |
| p2s_base | midi_ref | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,688 | 0 | 2 | 10 |
| p2s_sans_enharmonic | audio | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,875 | 0 | 2 | 10 |
| p2s_sans_meter | audio | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,875 | 0 | 2 | 10 |
| p2s_sans_modulation | audio | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,875 | 0 | 2 | 10 |
| p2s_v1 | audio | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,875 | 0 | 2 | 10 |
| p2s_v1 | midi_ref | B06_Chopin_Etudes_op_10_12 | 16 | 16 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,002 | 0,688 | 0 | 2 | 10 |
| rubato | audio | B06_Chopin_Etudes_op_10_12 | 20 | 16 | 6/8 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,009 | 1,850 | 0 | 2 | 8 |
| naive_m21 | midi_ref | B07_Chopin_Polonaises_53 | 15 | 16 | 4/4 | 3/4 | 0 | -4 | 1 | 0,378 | 0,014 | 0,000 | 7,267 | 28 | 4 | 3 |
| p2s | audio | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,000 | 0,000 | 2,000 | 0 | 0 | 10 |
| p2s | midi_ref | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,000 | 0,000 | 2,000 | 0 | 0 | 10 |
| p2s_base | audio | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,317 | 2,000 | 0 | 0 | 8 |
| p2s_base | midi_ref | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,314 | 2,000 | 0 | 0 | 8 |
| p2s_sans_enharmonic | audio | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,000 | 0,000 | 2,000 | 0 | 0 | 10 |
| p2s_sans_meter | audio | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | -4 | -4 | 2 | 0,000 | 0,000 | 0,000 | 2,000 | 0 | 0 | 10 |
| p2s_sans_modulation | audio | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,317 | 2,000 | 0 | 0 | 8 |
| p2s_v1 | audio | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,317 | 2,000 | 0 | 0 | 8 |
| p2s_v1 | midi_ref | B07_Chopin_Polonaises_53 | 16 | 16 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,314 | 2,000 | 0 | 0 | 8 |
| rubato | audio | B07_Chopin_Polonaises_53 | 27 | 16 | 3/4 | 3/4 | 4 | -4 | 2 | 0,000 | 0,000 | 0,683 | 1,704 | 0 | 2 | 7 |
| naive_m21 | midi_ref | B08_Debussy_Pour_le_Piano_1 | 15 | 25 | 4/4 | 3/4 | 0 | 0 | 1 | 0,455 | 0,020 | 0,000 | 6,533 | 5 | 4 | 5 |
| p2s | audio | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,009 | 0,000 | 3,400 | 0 | 2 | 10 |
| p2s | midi_ref | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 2,680 | 0 | 2 | 10 |
| p2s_base | audio | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,009 | 0,000 | 3,400 | 0 | 2 | 10 |
| p2s_base | midi_ref | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 2,680 | 0 | 2 | 10 |
| p2s_sans_enharmonic | audio | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,009 | 0,000 | 3,400 | 0 | 2 | 10 |
| p2s_sans_meter | audio | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,009 | 0,000 | 3,400 | 0 | 2 | 10 |
| p2s_sans_modulation | audio | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,009 | 0,000 | 3,400 | 0 | 2 | 10 |
| p2s_v1 | audio | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,009 | 0,000 | 3,400 | 0 | 2 | 10 |
| p2s_v1 | midi_ref | B08_Debussy_Pour_le_Piano_1 | 25 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 2,680 | 0 | 2 | 10 |
| rubato | audio | B08_Debussy_Pour_le_Piano_1 | 26 | 25 | 3/4 | 3/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 5,654 | 2 | 2 | 10 |
| naive_m21 | midi_ref | B09_Liszt_Concert_Etude_S145_2 | 15 | 29 | 4/4 | 6/8 | 0 | 3 | 1 | 0,346 | 0,000 | 0,000 | 4,867 | 29 | 2 | 3 |
| p2s | audio | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,706 | 0 | 0 | 9 |
| p2s | midi_ref | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,500 | 0 | 0 | 9 |
| p2s_base | audio | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,706 | 0 | 0 | 9 |
| p2s_base | midi_ref | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,500 | 0 | 0 | 9 |
| p2s_sans_enharmonic | audio | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,706 | 0 | 0 | 9 |
| p2s_sans_meter | audio | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,706 | 0 | 0 | 9 |
| p2s_sans_modulation | audio | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,706 | 0 | 0 | 9 |
| p2s_v1 | audio | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,706 | 0 | 0 | 9 |
| p2s_v1 | midi_ref | B09_Liszt_Concert_Etude_S145_2 | 34 | 29 | 6/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,005 | 3,500 | 0 | 0 | 9 |
| rubato | audio | B09_Liszt_Concert_Etude_S145_2 | 67 | 29 | 3/8 | 6/8 | 3 | 3 | 2 | 0,000 | 0,000 | 0,007 | 1,463 | 0 | 0 | 8 |
| naive_m21 | midi_ref | B10_Rachmaninoff_Preludes_op_23_6 | 16 | 9 | 4/4 | 4/4 | 0 | -3 | 1 | 0,472 | 0,005 | 0,000 | 9,438 | 26 | 5 | 3 |
| p2s | audio | B10_Rachmaninoff_Preludes_op_23_6 | 9 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,011 | 0,889 | 0 | 2 | 10 |
| p2s | midi_ref | B10_Rachmaninoff_Preludes_op_23_6 | 19 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,014 | 0,947 | 0 | 2 | 9 |
| p2s_base | audio | B10_Rachmaninoff_Preludes_op_23_6 | 19 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,010 | 0,684 | 0 | 2 | 9 |
| p2s_base | midi_ref | B10_Rachmaninoff_Preludes_op_23_6 | 19 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,014 | 0,947 | 0 | 2 | 9 |
| p2s_sans_enharmonic | audio | B10_Rachmaninoff_Preludes_op_23_6 | 9 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,011 | 0,889 | 0 | 2 | 10 |
| p2s_sans_meter | audio | B10_Rachmaninoff_Preludes_op_23_6 | 19 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,010 | 0,684 | 0 | 2 | 9 |
| p2s_sans_modulation | audio | B10_Rachmaninoff_Preludes_op_23_6 | 9 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,011 | 0,889 | 0 | 2 | 10 |
| p2s_v1 | audio | B10_Rachmaninoff_Preludes_op_23_6 | 19 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,010 | 0,684 | 0 | 2 | 9 |
| p2s_v1 | midi_ref | B10_Rachmaninoff_Preludes_op_23_6 | 19 | 9 | 4/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,014 | 0,947 | 0 | 2 | 9 |
| rubato | audio | B10_Rachmaninoff_Preludes_op_23_6 | 17 | 9 | 2/4 | 4/4 | -3 | -3 | 2 | 0,000 | 0,000 | 0,033 | 0,882 | 0 | 2 | 8 |
| naive_m21 | midi_ref | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 15 | 19 | 4/4 | 3/4 | 0 | -4 | 1 | 0,366 | 0,015 | 0,000 | 7,200 | 30 | 3 | 2 |
| p2s | audio | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,526 | 0 | 0 | 9 |
| p2s | midi_ref | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,632 | 0 | 0 | 9 |
| p2s_base | audio | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,526 | 0 | 0 | 9 |
| p2s_base | midi_ref | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,632 | 0 | 0 | 9 |
| p2s_sans_enharmonic | audio | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,526 | 0 | 0 | 9 |
| p2s_sans_meter | audio | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,526 | 0 | 0 | 9 |
| p2s_sans_modulation | audio | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,526 | 0 | 0 | 9 |
| p2s_v1 | audio | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,526 | 0 | 0 | 9 |
| p2s_v1 | midi_ref | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 19 | 19 | 3/4 | 3/4 | 5 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,632 | 0 | 0 | 9 |
| rubato | audio | B11_Schubert_Impromptu_op.90_D.899_4_no_repeat | 21 | 19 | 3/4 | 3/4 | -3 | -4 | 2 | 0,000 | 0,000 | 0,000 | 0,524 | 0 | 0 | 8 |
| naive_m21 | midi_ref | B12_Schumann_Toccata | 16 | 30 | 4/4 | 2/4 | 0 | 0 | 1 | 0,341 | 0,019 | 0,000 | 9,438 | 103 | 3 | 3 |
| p2s | audio | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,967 | 0 | 2 | 10 |
| p2s | midi_ref | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,933 | 0 | 2 | 10 |
| p2s_base | audio | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,967 | 0 | 2 | 10 |
| p2s_base | midi_ref | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,933 | 0 | 2 | 10 |
| p2s_sans_enharmonic | audio | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,967 | 0 | 2 | 10 |
| p2s_sans_meter | audio | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,967 | 0 | 2 | 10 |
| p2s_sans_modulation | audio | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,967 | 0 | 2 | 10 |
| p2s_v1 | audio | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,967 | 0 | 2 | 10 |
| p2s_v1 | midi_ref | B12_Schumann_Toccata | 30 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,933 | 0 | 2 | 10 |
| rubato | audio | B12_Schumann_Toccata | 26 | 30 | 2/4 | 2/4 | 0 | 0 | 2 | 0,000 | 0,000 | 0,000 | 0,654 | 0 | 2 | 9 |

## Banc D — vitesse et mémoire (CPU 4 cœurs partagés, sans GPU)

RTF = temps de calcul / durée audio (plus bas = mieux). `rtf_wall` inclut le démarrage du processus (chargement des modèles, import Python). Pic RSS : max des processus enfants (Mo).

| system | bench | level | n | audio_s | rtf_ingest_moy | rtf_transcribe_moy | rtf_beats_moy | rtf_score_moy | rtf_engrave_moy | rtf_total_moy | rtf_wall_moy | peak_rss_mb_moy | peak_rss_mb_max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| p2s | A | audio | 10 | 60,000 | 0,005 | 1,272 | – | – | – | 1,279 | 1,298 | 1394,664 | 1394,664 |
| p2s | B | audio | 12 | 29,902 | 0,005 | 1,097 | 0,085 | 0,403 | 0,050 | 1,643 | 1,691 | 1424,390 | 1424,672 |
| p2s | B | midi_ref | 12 | 29,902 | – | – | 0,158 | 0,503 | – | 0,665 | 0,700 | 1216,118 | 1216,805 |
| p2s | T | audio | 2 | 108,116 | 0,007 | 0,768 | 0,056 | 0,321 | 0,024 | 1,177 | 1,192 | 1426,070 | 1427,320 |
| rubato_midi | A | audio | 10 | 60,000 | – | – | – | – | – | – | 1,867 | 5750,157 | 5750,258 |
| rubato_midi | B | audio | 12 | 29,902 | – | – | – | – | – | – | 2,586 | 5743,209 | 5743,293 |
| rubato_score | B | audio | 12 | 29,902 | – | – | – | – | – | – | 1,482 | 5701,527 | 5743,266 |
| rubato_score | T | audio | 2 | 108,116 | – | – | – | – | – | – | 0,531 | 5110,527 | 5122,598 |
