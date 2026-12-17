# Banc E — tableaux (généré par `bench/e.py report`)

19 extraits, 16 œuvres ; IC 95 % : bootstrap par œuvre (10 000 tirages).

| système | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MUSTER % ↓ | orthographe ↑ | chiffrage ↑ | armure ↑ | nb mesures ±10 % ↑ | vérif. /10 ↑ |
|---|---|---|---|---|---|---|---|---|---|---|
| p2s | 19 | 0,522 [0,395 ; 0,641] | 0,487 [0,352 ; 0,615] | 0,899 [0,871 ; 0,922] | 14,4 [10,8 ; 18,0] | 0,923 [0,806 ; 0,984] | 0,68 [0,43 ; 0,94] | 0,89 [0,72 ; 1,00] | 0,63 [0,38 ; 0,88] | 8,9 [8,4 ; 9,5] |
| p2s_keyauth | 19 | 0,522 [0,394 ; 0,641] | 0,487 [0,351 ; 0,615] | 0,904 [0,875 ; 0,931] | 14,4 [10,8 ; 18,0] | 0,923 [0,806 ; 0,984] | 0,68 [0,43 ; 0,94] | 0,95 [0,82 ; 1,00] | 0,63 [0,38 ; 0,88] | 9,0 [8,5 ; 9,6] |
| rubato | 19 | 0,590 [0,490 ; 0,699] | 0,570 [0,464 ; 0,684] | 0,802 [0,763 ; 0,839] | 15,1 [11,6 ; 18,6] | 0,866 [0,707 ; 0,983] | 0,47 [0,22 ; 0,72] | 0,68 [0,45 ; 0,89] | 0,21 [0,06 ; 0,38] | 8,1 [7,5 ; 8,6] |

Écarts appariés (a − b, IC 95 % par œuvre ; « a mieux » compte les extraits où a est meilleur pour une métrique ↓, inversé pour ↑) :

| comparaison | métrique | n | écart [IC 95 %] | a mieux / b mieux / égal |
|---|---|---|---|---|
| p2s − rubato | OMR-NED ↓ | 19 | -0,068 [-0,210 ; 0,066] | 13 / 6 / 0 |
| p2s − rubato | OMR-NED notes ↓ | 19 | -0,084 [-0,232 ; 0,057] | 12 / 7 / 0 |
| p2s − rubato | MV2H ↑ | 19 | 0,097 [0,057 ; 0,142] | 18 / 1 / 0 |
| p2s − rubato | MUSTER % ↓ | 17 | -0,7 [-3,4 ; 1,8] | 8 / 9 / 0 |
| p2s − rubato | orthographe ↑ | 19 | 0,057 [-0,011 ; 0,169] | 5 / 12 / 2 |
| p2s − rubato | armure ↑ | 19 | 0,21 [-0,06 ; 0,45] | 5 / 1 / 13 |
| p2s_keyauth − rubato | OMR-NED ↓ | 19 | -0,068 [-0,210 ; 0,066] | 13 / 6 / 0 |
| p2s_keyauth − rubato | OMR-NED notes ↓ | 19 | -0,084 [-0,232 ; 0,057] | 12 / 7 / 0 |
| p2s_keyauth − rubato | MV2H ↑ | 19 | 0,103 [0,068 ; 0,144] | 18 / 1 / 0 |
| p2s_keyauth − rubato | MUSTER % ↓ | 17 | -0,7 [-3,4 ; 1,8] | 8 / 9 / 0 |
| p2s_keyauth − rubato | orthographe ↑ | 19 | 0,057 [-0,011 ; 0,169] | 5 / 12 / 2 |
| p2s_keyauth − rubato | armure ↑ | 19 | 0,26 [0,06 ; 0,48] | 5 / 0 / 14 |
| p2s_keyauth − p2s | OMR-NED ↓ | 19 | -0,000 [-0,000 ; 0,000] | 1 / 0 / 18 |
| p2s_keyauth − p2s | OMR-NED notes ↓ | 19 | -0,000 [-0,000 ; 0,000] | 1 / 0 / 18 |
| p2s_keyauth − p2s | MV2H ↑ | 19 | 0,005 [0,000 ; 0,018] | 1 / 0 / 18 |
| p2s_keyauth − p2s | MUSTER % ↓ | 17 | 0,0 [0,0 ; 0,0] | 0 / 0 / 17 |
| p2s_keyauth − p2s | orthographe ↑ | 19 | -0,000 [-0,001 ; 0,000] | 0 / 1 / 18 |
| p2s_keyauth − p2s | armure ↑ | 19 | 0,05 [0,00 ; 0,18] | 1 / 0 / 18 |

Par période (OMR-NED moyen) :

| période | p2s | p2s_keyauth | rubato |
|---|---|---|---|
| baroque (7) | 0,593 | 0,593 | 0,430 |
| romantique (12) | 0,480 | 0,480 | 0,683 |

Par extrait (OMR-NED ; chiffrage sortie/réf. ; armure sortie/réf.) :

| extrait | p2s | p2s_keyauth | rubato | réf. chiffrage / armure |
|---|---|---|---|---|
| E01_Bach_BWV855_fugue | 0,108 (3/4, 2) | 0,106 (3/4, 1) | 0,071 (3/4, 1) | 3/4 / 1 |
| E03_Bach_BWV877_fugue | 0,848 (4/4, -5) | 0,848 (4/4, -5) | 0,863 (2/2, -5) | 4/4 / 6 |
| E04_Bach_BWV849_prelude_a | 0,658 (3/4, 4) | 0,658 (3/4, 4) | 0,413 (3/4, 4) | 6/4 / 4 |
| E05_Bach_BWV849_fugue_a | 0,860 (4/4, 4) | 0,860 (4/4, 4) | 0,194 (2/2, 5) | 2/2 / 4 |
| E06_Scarlatti_K525 | 0,218 (6/8, -1) | 0,218 (6/8, -1) | 0,245 (6/8, -1) | 6/8 / -1 |
| E12_Chopin_Rondo_op1_a | 0,476 (2/4, -3) | 0,476 (2/4, -3) | 0,568 (2/4, -3) | 2/4 / -3 |
| E13_Chopin_Rondo_op1_b | 0,460 (2/4, -3) | 0,460 (2/4, -3) | 0,501 (2/4, -3) | 2/4 / -3 |
| E14_Chopin_Polonaise_op26_2 | 0,666 (4/4, -6) | 0,666 (4/4, -6) | 0,746 (2/4, -6) | 3/4 / -6 |
| E15_Chopin_Polonaise_op44 | 0,633 (3/4, 3) | 0,633 (3/4, 3) | 0,672 (3/4, 3) | 3/4 / 3 |
| E16_Chopin_Valse_op34_1 | 0,426 (3/4, -4) | 0,426 (3/4, -4) | 0,763 (6/8, -4) | 3/4 / -4 |
| E17_Chopin_Mazurka_op17_1 | 0,320 (3/4, -2) | 0,320 (3/4, -2) | 0,549 (3/4, -2) | 3/4 / -2 |
| E18_Chopin_Mazurka_op17_2 | 0,244 (3/4, 1) | 0,244 (3/4, 1) | 0,564 (3/4, 1) | 3/4 / 1 |
| E19_Chopin_Mazurka_op17_3 | 0,850 (3/4, -4) | 0,850 (3/4, -4) | 0,873 (6/8, -4) | 3/4 / -4 |
| E20_Chopin_Mazurka_op17_4 | 0,311 (3/4, 0) | 0,311 (3/4, 0) | 0,837 (6/8, -1) | 3/4 / 0 |
| E21_Chopin_Mazurka_op33_1 | 0,211 (3/4, 5) | 0,211 (3/4, 5) | 0,462 (6/8, 5) | 3/4 / 5 |
| E22_Chopin_Mazurka_op7_3 | 0,833 (6/8, -4) | 0,833 (6/8, -4) | 0,753 (6/8, -4) | 3/4 / -4 |
| E23_Chopin_Mazurka_op6_2 | 0,331 (3/4, 4) | 0,331 (3/4, 4) | 0,913 (6/8, -4) | 3/4 / 4 |
| E24_Bach_BWV849_prelude_b | 0,602 (3/4, 4) | 0,602 (3/4, 4) | 0,541 (3/2, 5) | 6/4 / 4 |
| E25_Bach_BWV849_fugue_b | 0,859 (4/4, 4) | 0,859 (4/4, 4) | 0,685 (2/2, 5) | 2/2 / 4 |

Transkun (notes, contre le MIDI de jeu MAESTRO) : F1 attaque 0,991 [0,986 ; 0,995].
