# v4 — mesure robuste (`--meter-robust`) : avant / après

Généré par `bench/meter_v4.py report` depuis `meter_v4_eval.csv`. Moyennes appariées.

| Groupe | n | OMR-NED ↓ | MV2H ↑ | MUSTER ↓ | F barres ↑ | Chiffrage | Mesures ±10 % | OMR-NED mieux / pire |
|---|---|---|---|---|---|---|---|---|
| nonvu | 14 | 0,592 → 0,591 | 0,836 → 0,840 | 15,536 → 15,063 (n=13) | 0,438 → 0,552 | 9 → 9/14 | 9 → 9/14 | 0 / 0 |
| c1 | 24 | 0,697 → 0,639 | 0,832 → 0,848 | 13,644 → 13,597 | 0,510 → 0,571 | 10 → 12/24 | 10 → 12/24 | 4 / 1 |
| c2 | 8 | 0,513 → 0,432 | 0,845 → 0,855 | 15,568 → 15,568 | 0,661 → 0,752 (n=7) | 5 → 6/8 | 4 → 5/8 | 2 / 0 |
| bvu | 11 | 0,419 → 0,389 | 0,901 → 0,905 (n=10) | 10,342 → 10,376 | 0,801 → 0,864 | 10 → 10/11 | 9 → 9/11 | 1 / 0 |

Stabilité C1 (sortie identique à l'audio propre, nb de mesures et chiffrage) : avant 10/24, après 12/24.

## Œuvres non vues par DuET (B04 + T01-T03 30 s, 10 extraits longs Lpropre)

| Cond. | Extrait | OMR-NED av. → ap. | MV2H av. → ap. | Mesures (réf.) av. → ap. | Chiffrage (réf.) | F barres av. → ap. | Actions après |
|---|---|---|---|---|---|---|---|
| clean | B04_Beethoven_Piano_Sonatas_10-1 | 0,402 → 0,421 | 0,897 → 0,915 | 22 → 22 (22) | 2/4 → 2/4 (2/4) | 0,00 → 0,64 | stretch x0.5,split (changer, phase garder) |
| clean | T01_Schubert_Impromptu_op.90_D.899 | 0,124 → 0,124 | 0,998 → 0,998 | 9 → 9 (9) | 4/4 → 4/4 (4/4) | 1,00 → 1,00 |  (accord, phase garder) |
| clean | T02_Debussy_Images_Book_1_1_Reflet | 0,886 → 0,886 | 0,920 → 0,920 | 9 → 9 (9) | 4/4 → 4/4 (4/8) | 0,89 → 0,89 |  (accord, phase garder) |
| clean | T03_Rachmaninoff_Preludes_op_23_4 | 0,881 → 0,881 | 0,692 → 0,692 | 14 → 14 (9) | 3/4 → 3/4 (3/4) | 0,00 → 0,09 |  (accord, phase incertain) |
| long | P01_Beethoven_Piano_Sonatas_10-1 | 0,369 → 0,369 | 0,900 → 0,900 | 63 → 63 (62) | 2/4 → 2/4 (2/4) | 0,00 → 0,87 | stretch x0.5,split,phase+1 (changer, phase déplacer) |
| long | P02_Schubert_Impromptu_op.90_D.899 | 0,116 → 0,116 | 0,981 → 0,981 | 35 → 35 (35) | 4/4 → 4/4 (4/4) | 1,00 → 1,00 |  (accord, phase garder) |
| long | P04_Rachmaninoff_Preludes_op_23_4 | 0,838 → 0,838 | 0,756 → 0,756 | 29 → 29 (28) | 4/4 → 4/4 (3/4) | 0,18 → 0,18 |  (accord, phase garder) |
| long | P05_Bach_Fugue_bwv_846 | 0,888 → 0,861 | 0,848 → 0,886 | 21 → 21 (20) | 4/4 → 4/4 (4/4) | 0,00 → 0,00 | phase+3.5 (accord, phase déplacer) |
| long | P06_Chopin_Ballades_1 | 0,877 → 0,877 | 0,790 → 0,790 | 49 → 49 (30) | 2/4 → 2/4 (6/4) | 0,23 → 0,23 |  (accord, phase incertain) |
| long | P07_Haydn_Keyboard_Sonatas_31-1 | 0,234 → 0,234 | 0,931 → 0,931 | 34 → 34 (34) | 4/4 → 4/4 (4/4) | 0,94 → 0,94 |  (accord, phase garder) |
| long | P08_Liszt_Annees_de_pelerinage_2_1 | 0,963 → 0,963 | 0,808 → 0,808 | 7 → 7 (14) | 12/8 → 12/8 (6/8) | 0,00 → 0,00 |  (accord, phase garder) |
| long | P09_Mozart_Piano_Sonatas_12-1 | 0,231 → 0,231 | 0,773 → 0,773 | 83 → 83 (83) | 3/4 → 3/4 (3/4) | 0,99 → 0,99 |  (accord, phase garder) |
| long | P10_Schumann_Arabeske | 0,705 → 0,705 | 0,646 → 0,646 | 28 → 28 (15) | 2/8 → 2/8 (2/4) | 0,67 → 0,67 |  (accord, phase garder) |
| long | P11_Scriabin_Etudes_op_8_11 | 0,771 → 0,771 | 0,761 → 0,761 | 37 → 37 (17) | 3/4 → 3/4 (3/4) | 0,23 → 0,23 |  (accord, phase incertain) |

## Banc C1 : B02, B03 (vues), B04, T01-T03 (non vues) × smartphone fort, grande salle, piano droit, codec 128

| Cond. | Extrait | OMR-NED av. → ap. | MV2H av. → ap. | Mesures (réf.) av. → ap. | Chiffrage (réf.) | F barres av. → ap. | Actions après |
|---|---|---|---|---|---|---|---|
| phone_heavy | B02_Bach_Fugue_bwv_858 | 0,817 → 0,817 | 0,778 → 0,778 | 14 → 14 (7) | 4/4 → 4/4 (4/4) | 0,63 → 0,60 |  (accord, phase garder) |
| phone_heavy | B03_Beethoven_Piano_Sonatas_5-1 | 0,802 → 0,802 | 0,811 → 0,811 | 14 → 14 (28) | 4/4 → 4/4 (3/4) | 0,29 → 0,29 |  (accord, phase incertain) |
| phone_heavy | B04_Beethoven_Piano_Sonatas_10-1 | 0,850 → 0,723 | 0,766 → 0,864 | 22 → 11 (22) | 4/4 → 4/4 (2/4) | 0,00 → 0,48 | stretch x0.5,phase+2 (changer, phase déplacer) |
| phone_heavy | T01_Schubert_Impromptu_op.90_D.899 | 0,178 → 0,178 | 0,889 → 0,889 | 9 → 9 (9) | 4/4 → 4/4 (4/4) | 1,00 → 1,00 |  (accord, phase garder) |
| phone_heavy | T02_Debussy_Images_Book_1_1_Reflet | 0,907 → 0,907 | 0,887 → 0,887 | 10 → 10 (9) | 4/4 → 4/4 (4/8) | 0,89 → 0,89 |  (accord, phase garder) |
| phone_heavy | T03_Rachmaninoff_Preludes_op_23_4 | 0,897 → 0,882 | 0,709 → 0,699 | 10 → 11 (9) | 9/8 → 4/4 (3/4) | 0,00 → 0,10 | stretch x1.5 (changer, phase incertain) |
| reverb_hall | B02_Bach_Fugue_bwv_858 | 0,883 → 0,883 | 0,828 → 0,828 | 28 → 28 (7) | 2/4 → 2/4 (4/4) | 0,36 → 0,35 | split (accord, phase garder) |
| reverb_hall | B03_Beethoven_Piano_Sonatas_5-1 | 0,792 → 0,792 | 0,810 → 0,810 | 15 → 15 (28) | 4/4 → 4/4 (3/4) | 0,24 → 0,24 |  (accord, phase garder) |
| reverb_hall | B04_Beethoven_Piano_Sonatas_10-1 | 0,877 → 0,473 | 0,738 → 0,889 | 22 → 22 (22) | 4/4 → 2/4 (2/4) | 0,70 → 0,64 | stretch x0.5,split,phase+1 (changer, phase déplacer) |
| reverb_hall | T01_Schubert_Impromptu_op.90_D.899 | 0,143 → 0,143 | 0,896 → 0,896 | 9 → 9 (9) | 4/4 → 4/4 (4/4) | 1,00 → 1,00 |  (accord, phase garder) |
| reverb_hall | T02_Debussy_Images_Book_1_1_Reflet | 0,890 → 0,890 | 0,915 → 0,915 | 9 → 9 (9) | 4/4 → 4/4 (4/8) | 0,89 → 0,89 |  (accord, phase garder) |
| reverb_hall | T03_Rachmaninoff_Preludes_op_23_4 | 0,858 → 0,858 | 0,734 → 0,734 | 14 → 14 (9) | 3/4 → 3/4 (3/4) | 0,09 → 0,09 |  (accord, phase garder) |
| upright | B02_Bach_Fugue_bwv_858 | 0,836 → 0,210 | 0,796 → 0,912 | 14 → 7 (7) | 4/4 → 4/4 (4/4) | 0,63 → 0,92 | stretch x0.5 (changer, phase incertain) |
| upright | B03_Beethoven_Piano_Sonatas_5-1 | 0,707 → 0,707 | 0,866 → 0,866 | 21 → 21 (28) | 4/4 → 4/4 (3/4) | 0,41 → 0,33 |  (accord, phase garder) |
| upright | B04_Beethoven_Piano_Sonatas_10-1 | 0,735 → 0,836 | 0,783 → 0,775 | 23 → 23 (22) | 2/4 → 2/4 (2/4) | 0,00 → 0,00 | stretch x0.5,split,phase+0.5 (changer, phase déplacer) |
| upright | T01_Schubert_Impromptu_op.90_D.899 | 0,132 → 0,132 | 0,898 → 0,898 | 9 → 9 (9) | 4/4 → 4/4 (4/4) | 1,00 → 1,00 |  (accord, phase garder) |
| upright | T02_Debussy_Images_Book_1_1_Reflet | 0,884 → 0,884 | 0,917 → 0,917 | 10 → 10 (9) | 4/4 → 4/4 (4/8) | 0,84 → 0,84 |  (accord, phase garder) |
| upright | T03_Rachmaninoff_Preludes_op_23_4 | 0,945 → 0,945 | 0,705 → 0,705 | 10 → 10 (9) | 4/4 → 4/4 (3/4) | 0,10 → 0,10 |  (accord, phase incertain) |
| codec_yt128 | B02_Bach_Fugue_bwv_858 | 0,208 → 0,208 | 0,912 → 0,912 | 7 → 7 (7) | 4/4 → 4/4 (4/4) | 1,00 → 0,92 | stretch x0.5 (changer, phase garder) |
| codec_yt128 | B03_Beethoven_Piano_Sonatas_5-1 | 0,794 → 0,773 | 0,819 → 0,824 | 14 → 28 (28) | 4/4 → 2/4 (3/4) | 0,19 → 0,32 | split (accord, phase garder) |
| codec_yt128 | B04_Beethoven_Piano_Sonatas_10-1 | 0,711 → 0,424 | 0,878 → 0,915 | 11 → 22 (22) | 4/4 → 2/4 (2/4) | 0,00 → 0,64 | stretch x0.5,split (changer, phase garder) |
| codec_yt128 | T01_Schubert_Impromptu_op.90_D.899 | 0,125 → 0,125 | 0,998 → 0,998 | 9 → 9 (9) | 4/4 → 4/4 (4/4) | 1,00 → 1,00 |  (accord, phase garder) |
| codec_yt128 | T02_Debussy_Images_Book_1_1_Reflet | 0,886 → 0,886 | 0,920 → 0,920 | 9 → 9 (9) | 4/4 → 4/4 (4/8) | 0,89 → 0,89 |  (accord, phase garder) |
| codec_yt128 | T03_Rachmaninoff_Preludes_op_23_4 | 0,870 → 0,870 | 0,710 → 0,710 | 16 → 16 (9) | 3/4 → 3/4 (3/4) | 0,10 → 0,18 |  (accord, phase garder) |

## Banc C2 : 8 enregistrements réels

| Cond. | Extrait | OMR-NED av. → ap. | MV2H av. → ap. | Mesures (réf.) av. → ap. | Chiffrage (réf.) | F barres av. → ap. | Actions après |
|---|---|---|---|---|---|---|---|
| reel | C2_07_Schumann_Traumerei | 0,468 → 0,468 | 0,762 → 0,762 | 7 → 7 (6) | 4/4 → 4/4 (4/4) | 0,83 → 0,77 |  (accord, phase incertain) |
| reel | C2_11_Chopin_Valse_la_mineur_B150 | 0,309 → 0,309 | 0,923 → 0,923 | 21 → 21 (19) | 3/4 → 3/4 (3/4) | 0,95 → 0,95 |  (accord, phase garder) |
| reel | C2_13_Chopin_Prelude_op28_14 | 0,182 → 0,182 | 0,875 → 0,875 | 17 → 17 (18) | 2/2 → 2/2 (4/4) | 0,86 → 0,86 |  (accord, phase garder) |
| reel | C2_14_Chopin_Mazurka_op24_4 | 0,261 → 0,261 | 0,846 → 0,846 | 19 → 19 (20) | 3/4 → 3/4 (3/4) | 0,77 → 0,87 |  (trop faible, phase garder) |
| reel | C2_15_Chopin_Nocturne_do_mineur_B1 | 0,508 → 0,242 | 0,942 → 0,959 | 15 → 8 (8) | 2/4 → 4/4 (4/4) | – → – | merge (accord, phase garder) |
| reel | C2_16_Joplin_Solace_piano_droit | 0,893 → 0,893 | 0,776 → 0,776 | 10 → 10 (5) | 3/4 → 3/4 (2/4) | 0,27 → 0,27 |  (accord, phase mesure non constante ou trop courte) |
| reel | C2_17_Debussy_La_plus_que_lente | 0,585 → 0,585 | 0,795 → 0,795 | 21 → 21 (21) | 3/4 → 3/4 (3/4) | 0,95 → 0,95 |  (trop faible, phase garder) |
| reel | C2_18_Debussy_Doctor_Gradus | 0,900 → 0,512 | 0,841 → 0,906 | 18 → 18 (18) | 4/4 → 4/4 (4/4) | 0,00 → 0,59 | phase+3.5 (accord, phase déplacer) |

## Banc B vu (11 extraits, audio propre) : non-régression

| Cond. | Extrait | OMR-NED av. → ap. | MV2H av. → ap. | Mesures (réf.) av. → ap. | Chiffrage (réf.) | F barres av. → ap. | Actions après |
|---|---|---|---|---|---|---|---|
| clean | B01_Bach_Prelude_bwv_862 | 0,085 → 0,085 | 0,975 → 0,975 | 18 → 18 (18) | 3/4 → 3/4 (3/4) | 1,00 → 1,00 |  (accord, phase garder) |
| clean | B02_Bach_Fugue_bwv_858 | 0,213 → 0,213 | 0,899 → 0,899 | 7 → 7 (7) | 4/4 → 4/4 (4/4) | 0,83 → 0,77 | stretch x0.5 (changer, phase garder) |
| clean | B03_Beethoven_Piano_Sonatas_5-1 | 0,795 → 0,769 | 0,820 → 0,826 | 14 → 28 (28) | 4/4 → 2/4 (3/4) | 0,19 → 0,36 | split (accord, phase garder) |
| clean | B05_Beethoven_Piano_Sonatas_16-1 | 0,138 → 0,138 | 0,982 → 0,982 | 36 → 36 (36) | 2/4 → 2/4 (2/4) | 0,99 → 0,99 |  (accord, phase garder) |
| clean | B06_Chopin_Etudes_op_10_12 | 0,504 → 0,504 | 0,880 → 0,880 | 16 → 16 (16) | 4/4 → 4/4 (4/4) | 0,75 → 0,81 |  (accord, phase garder) |
| clean | B07_Chopin_Polonaises_53 | 0,151 → 0,151 | 0,985 → 0,985 | 16 → 16 (16) | 3/4 → 3/4 (3/4) | 1,00 → 1,00 |  (accord, phase garder) |
| clean | B08_Debussy_Pour_le_Piano_1 | 0,439 → 0,439 | 0,862 → 0,862 | 25 → 25 (25) | 3/4 → 3/4 (3/4) | 1,00 → 1,00 |  (accord, phase garder) |
| clean | B09_Liszt_Concert_Etude_S145_2 | 0,564 → 0,564 | – → – | 34 → 34 (29) | 6/8 → 6/8 (6/8) | 0,93 → 0,91 |  (accord, phase mesure non constante ou trop courte) |
| clean | B10_Rachmaninoff_Preludes_op_23_6 | 0,693 → 0,381 | 0,892 → 0,930 | 9 → 10 (9) | 4/4 → 4/4 (4/4) | 0,12 → 0,67 | stretch x0.5,phase+3.5 (changer, phase déplacer) |
| clean | B11_Schubert_Impromptu_op.90_D.899 | 0,846 → 0,846 | 0,794 → 0,794 | 19 → 19 (19) | 3/4 → 3/4 (3/4) | 1,00 → 1,00 |  (accord, phase garder) |
| clean | B12_Schumann_Toccata | 0,185 → 0,185 | 0,918 → 0,918 | 30 → 30 (30) | 2/4 → 2/4 (2/4) | 1,00 → 1,00 |  (accord, phase garder) |

