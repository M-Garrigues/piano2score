# Banc C — tableaux générés (bench/c_report.py)

Commentaire, méthode et limites : `rapport-C.md`. Ne pas éditer à la main.

## C1 — audio dégradé, vérité exacte

### Banc A dégradé — notes (10 × 60 s MAESTRO)

| condition | type | niveau | n | P attaques | R attaques | F1 attaques | Δ F1 att. | F1 att.+fin | Δ F1 att.+fin | F1 min (extrait) |
|---|---|---|---|---|---|---|---|---|---|---|
| clean | propre | 0 | 10 | 0,998 | 0,976 | 0,986 | – | 0,927 | – | 0,941 |
| codec_yt128 | codec | 1 | 10 | 0,997 | 0,975 | 0,986 | -0,001 | 0,926 | -0,000 | 0,937 |
| codec_opus48 | codec | 2 | 10 | 0,997 | 0,974 | 0,985 | -0,001 | 0,923 | -0,004 | 0,933 |
| codec_aac32 | codec | 3 | 10 | 0,996 | 0,968 | 0,982 | -0,005 | 0,909 | -0,017 | 0,923 |
| reverb_room | réverbération | 1 | 10 | 0,997 | 0,966 | 0,981 | -0,006 | 0,905 | -0,022 | 0,921 |
| reverb_hall | réverbération | 2 | 10 | 0,992 | 0,906 | 0,945 | -0,042 | 0,775 | -0,152 | 0,826 |
| phone_light | téléphone | 1 | 10 | 0,997 | 0,972 | 0,984 | -0,003 | 0,908 | -0,019 | 0,930 |
| phone_heavy | téléphone | 2 | 10 | 0,976 | 0,890 | 0,928 | -0,058 | 0,734 | -0,193 | 0,782 |
| detune_m25 | désaccord | 1 | 10 | 0,998 | 0,971 | 0,984 | -0,003 | 0,924 | -0,002 | 0,926 |
| detune_p30 | désaccord | 2 | 10 | 0,998 | 0,964 | 0,980 | -0,006 | 0,915 | -0,012 | 0,910 |
| upright | timbre | 1 | 10 | 0,991 | 0,966 | 0,978 | -0,009 | 0,812 | -0,114 | 0,905 |
| combo_phone_yt | combiné | 3 | 10 | 0,996 | 0,950 | 0,971 | -0,015 | 0,850 | -0,077 | 0,877 |

### Banc B dégradé — partition (15 extraits ASAP ≈ 30 s, chaîne complète)

| condition | F1 att. (B) | OMR-NED | Δ OMR-NED | OMR-NED notes | MV2H (13) | Δ MV2H | MV2H métrique | MV2H harmonie | chiffrage | armure | mesures ±10 % | vérifs /10 | extraits OMR-NED +0,05 | points meter |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clean | 0,927 | 0,460 | – | 0,438 | 0,896 | – | 0,768 | 0,922 | 13/15 | 14/15 | 12/15 | 9,600 |  | 13,000 |
| codec_yt128 | 0,927 | 0,487 | 0,027 | 0,466 | 0,897 | 0,001 | 0,767 | 0,922 | 12/15 | 14/15 | 11/15 | 9,467 | 2 | 13,000 |
| codec_opus48 | 0,926 | 0,463 | 0,003 | 0,442 | 0,899 | 0,002 | 0,775 | 0,922 | 13/15 | 14/15 | 12/15 | 9,600 | 1 | 12,000 |
| codec_aac32 | 0,923 | 0,478 | 0,018 | 0,458 | 0,899 | 0,003 | 0,782 | 0,922 | 13/15 | 14/15 | 11/15 | 9,400 | 2 | 14,000 |
| reverb_room | 0,922 | 0,556 | 0,096 | 0,545 | 0,892 | -0,004 | 0,745 | 0,920 | 11/15 | 14/15 | 9/15 | 9,200 | 5 | 9,000 |
| reverb_hall | 0,898 | 0,602 | 0,141 | 0,587 | 0,863 | -0,033 | 0,701 | 0,843 | 11/15 | 11/15 | 9/15 | 9,000 | 7 | 7,000 |
| phone_light | 0,924 | 0,530 | 0,070 | 0,511 | 0,894 | -0,003 | 0,777 | 0,882 | 11/15 | 13/15 | 10/15 | 9,267 | 3 | 9,000 |
| phone_heavy | 0,874 | 0,616 | 0,155 | 0,598 | 0,842 | -0,055 | 0,616 | 0,882 | 11/15 | 12/15 | 8/15 | 8,733 | 10 | 10,000 |
| detune_m25 | 0,925 | 0,510 | 0,050 | 0,494 | 0,907 | 0,011 | 0,819 | 0,922 | 10/15 | 14/15 | 10/15 | 9,133 | 3 | 12,000 |
| detune_p30 | 0,925 | 0,537 | 0,077 | 0,519 | 0,884 | -0,012 | 0,777 | 0,843 | 10/15 | 12/15 | 10/15 | 9,133 | 3 | 10,000 |
| upright | 0,984 | 0,588 | 0,127 | 0,575 | 0,866 | -0,030 | 0,662 | 0,882 | 11/15 | 13/15 | 8/15 | 8,867 | 8 | 9,000 |
| combo_phone_yt | 0,916 | 0,570 | 0,110 | 0,556 | 0,877 | -0,019 | 0,765 | 0,844 | 10/15 | 12/15 | 9/15 | 9,000 | 5 | 10,000 |

### Banc B dégradé — œuvres du test de DuET (sans fuite) vs œuvres vues par DuET

| condition | n test DuET | OMR-NED test DuET | Δ test DuET | MV2H test DuET | n entraînement DuET | OMR-NED entraînement DuET | Δ entraînement DuET | MV2H entraînement DuET |
|---|---|---|---|---|---|---|---|---|
| clean | 4 | 0,573 | – | 0,877 | 11 | 0,419 | – | 0,901 |
| codec_yt128 | 4 | 0,648 | 0,075 | 0,877 | 11 | 0,428 | 0,009 | 0,902 |
| codec_opus48 | 4 | 0,560 | -0,013 | 0,882 | 11 | 0,428 | 0,009 | 0,901 |
| codec_aac32 | 4 | 0,568 | -0,005 | 0,886 | 11 | 0,445 | 0,026 | 0,896 |
| reverb_room | 4 | 0,629 | 0,056 | 0,885 | 11 | 0,530 | 0,111 | 0,895 |
| reverb_hall | 4 | 0,692 | 0,119 | 0,821 | 11 | 0,569 | 0,150 | 0,858 |
| phone_light | 4 | 0,583 | 0,010 | 0,875 | 11 | 0,511 | 0,092 | 0,897 |
| phone_heavy | 4 | 0,708 | 0,135 | 0,813 | 11 | 0,582 | 0,163 | 0,849 |
| detune_m25 | 4 | 0,573 | 0,000 | 0,887 | 11 | 0,487 | 0,068 | 0,915 |
| detune_p30 | 4 | 0,580 | 0,006 | 0,867 | 11 | 0,522 | 0,103 | 0,888 |
| upright | 4 | 0,674 | 0,101 | 0,826 | 11 | 0,556 | 0,137 | 0,884 |
| combo_phone_yt | 4 | 0,645 | 0,072 | 0,873 | 11 | 0,543 | 0,124 | 0,879 |

### Pire extrait par condition

| condition | pire extrait B | Δ OMR-NED | pire extrait A | Δ F1 att. |
|---|---|---|---|---|
| codec_yt128 | B04_Beethoven_Piano_Sonatas_10-1 | 0,309 | A04_Liszt | -0,004 |
| codec_opus48 | B09_Liszt_Concert_Etude_S145_2 | 0,096 | A04_Liszt | -0,008 |
| codec_aac32 | B08_Debussy_Pour_le_Piano_1 | 0,145 | A04_Liszt | -0,018 |
| reverb_room | B02_Bach_Fugue_bwv_858 | 0,621 | A04_Liszt | -0,020 |
| reverb_hall | B02_Bach_Fugue_bwv_858 | 0,669 | A04_Liszt | -0,115 |
| phone_light | B02_Bach_Fugue_bwv_858 | 0,622 | A04_Liszt | -0,011 |
| phone_heavy | B02_Bach_Fugue_bwv_858 | 0,603 | A04_Liszt | -0,159 |
| detune_m25 | B08_Debussy_Pour_le_Piano_1 | 0,501 | A04_Liszt | -0,014 |
| detune_p30 | B02_Bach_Fugue_bwv_858 | 0,621 | A04_Liszt | -0,031 |
| upright | B02_Bach_Fugue_bwv_858 | 0,622 | A04_Liszt | -0,036 |
| combo_phone_yt | B02_Bach_Fugue_bwv_858 | 0,666 | A04_Liszt | -0,064 |

## C2 — enregistrements réels, partition de référence

| extrait | genre | prise | durée s | F1 att. ≈ (±100 ms) | F1 classes ≈ | OMR-NED | OMR-NED notes | MV2H | chiffrage sortie (réf.) | armure sortie (réf.) | mesures sortie (réf.) | vérifs /10 | points review |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Schumann_Traumerei | romantique lent | piano, Musopen (≈ 2008) | 29,250 | 0,813 | 0,827 | 0,468 | 0,422 | 0,762 | 4/4 (4/4) | -1 (-1) | 7 (6) | 9 | 3 |
| Chopin_Valse_la_mineur_B150 | valse | piano, Musopen | 31,062 | 0,818 | 0,832 | 0,309 | 0,253 | 0,923 | 3/4 (3/4) | 0 (0) | 21 (19) | 8 | 0 |
| Chopin_Prelude_op28_14 | romantique rapide (unissons en triolets) | piano, Musopen | 24,804 | 0,749 | 0,749 | 0,182 | 0,171 | 0,875 | 2/2 (4/4) | -6 (-6) | 17 (18) | 8 | 21 |
| Chopin_Mazurka_op24_4 | danse romantique (mazurka) | piano, Musopen | 30,736 | 0,766 | 0,792 | 0,261 | 0,175 | 0,846 | 3/4 (3/4) | -5 (-5) | 19 (20) | 10 | 5 |
| Chopin_Nocturne_do_mineur_B108 | nocturne lent | piano, Musopen | 30,980 | 0,783 | 0,791 | 0,508 | 0,460 | 0,942 | 2/4 (4/4) | -3 (-3) | 15 (8) | 7 | 7 |
| Joplin_Solace_piano_droit | ragtime (tango/habanera) | vieux piano droit, prise amateur | 28,623 | 0,760 | 0,760 | 0,893 | 0,887 | 0,776 | 3/4 (2/4) | 0 (0) | 10 (5) | 7 | 3 |
| Debussy_La_plus_que_lente | valse lente, rubato | piano de concert, studio (OnClassical) | 29,993 | 0,830 | 0,841 | 0,585 | 0,348 | 0,795 | 3/4 (3/4) | -5 (-6) | 21 (21) | 9 | 2 |
| Debussy_Doctor_Gradus | étude rapide (doubles croches continues) | piano de concert, studio (OnClassical) | 29,645 | 0,898 | 0,898 | 0,900 | 0,901 | 0,841 | 4/4 (4/4) | 0 (0) | 18 (18) | 10 | 3 |
| **moyenne (8)** | – | – | 29,387 | 0,802 | 0,811 | 0,513 | 0,452 | 0,845 | 5/8 justes | 7/8 justes | 4/8 à ±10 % | 8,500 | 5,500 |

### Validation de l'alignement C2 sur le banc B (barres de mesure vs annotations ASAP)

Erreur absolue médiane par extrait : médiane 0,024 s ; part des barres à ±150 ms : 0,89 (min 0,71) ; erreur max. : 0,99 s.
