# v5 — orthographe et armure : tableaux par extrait

Produit par `bench/spell_v5.py report` (données : `spell_v5_eval.csv`). Orthographe : notes appariées à la référence (alignement des suites de hauteurs MIDI), nom + altération identiques ; moyennes micro (toutes notes). OMR-NED, MV2H, MUSTER : moyennes sur les extraits où la variante et la base sont évaluées.

## Résumé par groupe

### Œuvres non vues par DuET (B04 + T01-T03 30 s, 10 extraits longs) (n = 14)

| Variante | Armure juste | Orthographe (notes) | Orth. notes altérées | Erreurs | OMR-NED ↓ | MV2H ↑ | MV2H harmonie | MUSTER ↓ |
|---|---|---|---|---|---|---|---|---|
| base | 11/14 | 97.98 % | 94.0 % | 113 | 0,591 | 0,840 | 0,856 | 15,1 (n=13) |
| keycfg | 13/14 | 98.12 % | 94.4 % | 105 | 0,589 | 0,861 | 0,962 | 15,1 (n=13) |
| pse_notes | 11/14 | 98.98 % | 96.9 % | 57 | 0,590 | 0,840 | 0,856 | 15,1 (n=13) |
| pse | 10/14 | 99.16 % | 97.5 % | 47 | 0,590 | 0,840 | 0,855 | 15,1 (n=13) |
| keycfg_pse_notes | 13/14 | 99.12 % | 97.4 % | 49 | 0,588 | 0,861 | 0,962 | 15,1 (n=13) |
| keycfg_pse | 10/14 | 99.16 % | 97.5 % | 47 | 0,590 | 0,840 | 0,855 | 15,1 (n=13) |

### C2 : 8 enregistrements réels (n = 8)

| Variante | Armure juste | Orthographe (notes) | Orth. notes altérées | Erreurs | OMR-NED ↓ | MV2H ↑ | MV2H harmonie | MUSTER ↓ |
|---|---|---|---|---|---|---|---|---|
| base | 7/8 | 96.34 % | 90.6 % | 52 | 0,432 | 0,855 | 0,921 | 15,6 |
| keycfg | 7/8 | 96.34 % | 90.6 % | 52 | 0,432 | 0,855 | 0,921 | 15,6 |
| pse_notes | 7/8 | 96.27 % | 90.3 % | 53 | 0,426 | 0,855 | 0,921 | 15,6 |
| pse | 8/8 | 96.27 % | 90.3 % | 53 | 0,403 | 0,868 | 0,982 | 15,6 |
| keycfg_pse_notes | 7/8 | 96.27 % | 90.3 % | 53 | 0,426 | 0,855 | 0,921 | 15,6 |
| keycfg_pse | 8/8 | 96.27 % | 90.3 % | 53 | 0,403 | 0,868 | 0,982 | 15,6 |

### Banc B vu (11 extraits) : contrôle (n = 11)

| Variante | Armure juste | Orthographe (notes) | Orth. notes altérées | Erreurs | OMR-NED ↓ | MV2H ↑ | MV2H harmonie | MUSTER ↓ |
|---|---|---|---|---|---|---|---|---|
| base | 10/11 | 92.19 % | 80.7 % | 280 | 0,389 | 0,905 (n=10) | 0,899 (n=10) | 10,4 |
| keycfg | 9/11 | 92.19 % | 80.7 % | 280 | 0,390 | 0,895 (n=10) | 0,849 (n=10) | 10,4 |
| pse_notes | 10/11 | 91.85 % | 80.3 % | 292 | 0,389 | 0,905 (n=10) | 0,899 (n=10) | 10,4 |
| pse | 8/11 | 91.91 % | 80.4 % | 290 | 0,390 | 0,885 (n=10) | 0,799 (n=10) | 10,4 |
| keycfg_pse_notes | 9/11 | 91.85 % | 80.3 % | 292 | 0,390 | 0,895 (n=10) | 0,849 (n=10) | 10,4 |
| keycfg_pse | 8/11 | 91.91 % | 80.4 % | 290 | 0,390 | 0,885 (n=10) | 0,799 (n=10) | 10,4 |

## Par extrait (armure sortie, ✗ = fausse ; erreurs d'orthographe)

| Groupe | Extrait | Armure réf. | base (armure / erreurs) | keycfg (armure / erreurs) | pse_notes (armure / erreurs) | pse (armure / erreurs) | keycfg_pse_notes (armure / erreurs) | keycfg_pse (armure / erreurs) |
|---|---|---|---|---|---|---|---|---|
| nonvu | B04_Beethoven_Piano_Sonatas_10-1 | 1 | +1 / 2 | +1 / 2 | +1 / 0 | +1 / 0 | +1 / 0 | +1 / 0 |
| nonvu | T01_Schubert_Impromptu_op.90_D.899 | -3 | -3 / 0 | -3 / 0 | -3 / 0 | -2 ✗ / 0 | -3 / 0 | -2 ✗ / 0 |
| nonvu | T02_Debussy_Images_Book_1_1_Reflet | -5 | -5 / 1 | -5 / 1 | -5 / 1 | -5 / 1 | -5 / 1 | -5 / 1 |
| nonvu | T03_Rachmaninoff_Preludes_op_23_4 | 2 | +2 / 0 | +2 / 0 | +2 / 0 | +2 / 0 | +2 / 0 | +2 / 0 |
| nonvu | P01_Beethoven_Piano_Sonatas_10-1 | 1 | +1 / 5 | +1 / 5 | +1 / 2 | +2 ✗ / 3 | +1 / 2 | +2 ✗ / 3 |
| nonvu | P02_Schubert_Impromptu_op.90_D.899 | -3 | -3 / 2 | -3 / 2 | -3 / 1 | -3 / 1 | -3 / 1 | -3 / 1 |
| nonvu | P04_Rachmaninoff_Preludes_op_23_4 | 2 | +2 / 7 | +2 / 7 | +2 / 5 | +2 / 5 | +2 / 5 | +2 / 5 |
| nonvu | P05_Bach_Fugue_bwv_846 | 0 | +0 / 0 | +0 / 0 | +0 / 0 | +0 / 0 | +0 / 0 | +0 / 0 |
| nonvu | P06_Chopin_Ballades_1 | -2 | -2 / 27 | -2 / 27 | -2 / 9 | -2 / 9 | -2 / 9 | -2 / 9 |
| nonvu | P07_Haydn_Keyboard_Sonatas_31-1 | 4 | +4 / 4 | +4 / 4 | +4 / 7 | +5 ✗ / 6 | +4 / 7 | +5 ✗ / 6 |
| nonvu | P08_Liszt_Annees_de_pelerinage_2_1 | 3 | +2 ✗ / 12 | +3 / 11 | +2 ✗ / 0 | +3 / 0 | +3 / 0 | +3 / 0 |
| nonvu | P09_Mozart_Piano_Sonatas_12-1 | -1 | -3 ✗ / 23 | -1 / 16 | -3 ✗ / 19 | +0 ✗ / 9 | -1 / 11 | +0 ✗ / 9 |
| nonvu | P10_Schumann_Arabeske | 0 | -1 ✗ / 0 | -1 ✗ / 0 | -1 ✗ / 0 | +0 / 0 | -1 ✗ / 0 | +0 / 0 |
| nonvu | P11_Scriabin_Etudes_op_8_11 | -5 | -5 / 30 | -5 / 30 | -5 / 13 | -5 / 13 | -5 / 13 | -5 / 13 |
| c2 | C2_07_Schumann_Traumerei | -1 | -1 / 0 | -1 / 0 | -1 / 0 | -1 / 0 | -1 / 0 | -1 / 0 |
| c2 | C2_11_Chopin_Valse_la_mineur_B150 | 0 | +0 / 2 | +0 / 2 | +0 / 0 | +0 / 0 | +0 / 0 | +0 / 0 |
| c2 | C2_13_Chopin_Prelude_op28_14 | -6 | -6 / 26 | -6 / 26 | -6 / 24 | -6 / 24 | -6 / 24 | -6 / 24 |
| c2 | C2_14_Chopin_Mazurka_op24_4 | -5 | -5 / 10 | -5 / 10 | -5 / 7 | -5 / 7 | -5 / 7 | -5 / 7 |
| c2 | C2_15_Chopin_Nocturne_do_mineur_B1 | -3 | -3 / 0 | -3 / 0 | -3 / 0 | -3 / 0 | -3 / 0 | -3 / 0 |
| c2 | C2_16_Joplin_Solace_piano_droit | 0 | +0 / 2 | +0 / 2 | +0 / 4 | +0 / 4 | +0 / 4 | +0 / 4 |
| c2 | C2_17_Debussy_La_plus_que_lente | -6 | -5 ✗ / 10 | -5 ✗ / 10 | -5 ✗ / 10 | -6 / 10 | -5 ✗ / 10 | -6 / 10 |
| c2 | C2_18_Debussy_Doctor_Gradus | 0 | +0 / 2 | +0 / 2 | +0 / 8 | +0 / 8 | +0 / 8 | +0 / 8 |
| bvu | B01_Bach_Prelude_bwv_862 | -4 | -4 / 0 | -3 ✗ / 0 | -4 / 0 | -3 ✗ / 0 | -3 ✗ / 0 | -3 ✗ / 0 |
| bvu | B02_Bach_Fugue_bwv_858 | 6 | +6 / 0 | +6 / 0 | +6 / 0 | +6 / 0 | +6 / 0 | +6 / 0 |
| bvu | B03_Beethoven_Piano_Sonatas_5-1 | -3 | -3 / 1 | -3 / 1 | -3 / 0 | -3 / 0 | -3 / 0 | -3 / 0 |
| bvu | B05_Beethoven_Piano_Sonatas_16-1 | 1 | +1 / 1 | +1 / 1 | +1 / 5 | +0 ✗ / 3 | +1 / 5 | +0 ✗ / 3 |
| bvu | B06_Chopin_Etudes_op_10_12 | -3 | -3 / 3 | -3 / 3 | -3 / 9 | -3 / 9 | -3 / 9 | -3 / 9 |
| bvu | B07_Chopin_Polonaises_53 | -4 | -4 / 23 | -4 / 23 | -4 / 14 | -4 / 14 | -4 / 14 | -4 / 14 |
| bvu | B08_Debussy_Pour_le_Piano_1 | 0 | +0 / 10 | +0 / 10 | +0 / 14 | +0 / 14 | +0 / 14 | +0 / 14 |
| bvu | B09_Liszt_Concert_Etude_S145_2 | 3 | +3 / 13 | +3 / 13 | +3 / 43 | +3 / 43 | +3 / 43 | +3 / 43 |
| bvu | B10_Rachmaninoff_Preludes_op_23_6 | -3 | -3 / 5 | -3 / 5 | -3 / 3 | -3 / 3 | -3 / 3 | -3 / 3 |
| bvu | B11_Schubert_Impromptu_op.90_D.899 | -4 | +5 ✗ / 171 | +5 ✗ / 171 | +5 ✗ / 173 | +5 ✗ / 173 | +5 ✗ / 173 | +5 ✗ / 173 |
| bvu | B12_Schumann_Toccata | 0 | +0 / 53 | +0 / 53 | +0 / 31 | +0 / 31 | +0 / 31 | +0 / 31 |
