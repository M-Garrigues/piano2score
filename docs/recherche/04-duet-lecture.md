# 04 — Lecture complète de DuET : papier, code, poids, données (12/12/2026)

Sources lues en entier :
- **Papier** : Wei Zeng & Ye Wang, *DuET: Note–Frame Dual Encoding for Piano Performance-to-Score Transcription*,
  arXiv **2610.21467v1** (15/10/2026, cs.SD), 14 pages, PDF et HTML. Le numéro est le bon. Il n'y a **ni annexe ni
  matériel supplémentaire** : six sections, tableaux 1 à 4, figures 1 à 3, références. Licence arXiv : distribution
  non exclusive.
- **Papier compagnon du jeu de données** : Zeng, Mathur & Wang, *Gangqinpu: A Multi-Genre, Multi-Task Piano Dataset
  with Aligned Audio, MIDI, and Musical Scores*, arXiv **2610.34694** (9 pages). Il n'est pas cité dans le papier
  DuET, qui annonçait seulement un « forthcoming dataset paper » (note 1, p. 8).
- **Code** : `third_party/DuET` au commit `ba5a214` (20/11/2026). C'est la tête actuelle de
  `github.com/wei-zeng98/DuET`, vérifiée par un clone frais : nous sommes à jour. Lus : README, `docs/*.md`,
  `src/duet/*.py`, `src/duet/readable/*` (gravure 1.3.1), `demo/README.md`.
- **Hugging Face** : modèle `Wayne42/DuET` (fiche, `config.json`), Space `Wayne42/DuET-demo` (`demo/app.py`), jeu de
  données `Wayne42/gangqinpu` (fiche publique ; le contenu est soumis à une demande d'accès), cartes de
  `SyMuPe/PERiScoPe` et `SyMuPe/PianoCoRe`.
- **Partage de test de MIDI2ScoreTransformer** (Beyer & Dai) : `midi2scoretransformer/constants.py` (`TEST_PIECE_IDS`)
  et `dataset.py`, croisés avec `metadata_R.csv` / `metadata_S.csv` d'ACPAS (dépôt `cheriell/ACPAS-dataset`).

Notation : « P§3.4 » = section 3.4 du papier DuET ; « G§3.5 » = section 3.5 du papier Gangqinpu ; « T2 » =
tableau 2 du papier DuET. Les chemins de code sont relatifs à `third_party/DuET/src/duet/`.

---

## 0. Ce qu'il faut retenir (8 points)

1. **Fuite d'entraînement quasi certaine sur notre banc B.** Le test ASAP de DuET = les groupes contenant les
   14 œuvres de test de MIDI2ScoreTransformer (G§3.5 ; fiche Gangqinpu, « Splits and groups »). Une seule de nos
   12 œuvres en fait partie : **Beethoven op. 14/2 (ASAP `10-1`, interprétation `Hou02M`)**. Les 11 autres sont
   presque sûrement dans l'entraînement de DuET (955 lignes ASAP en train, 50 en validation), **avec la même
   interprétation** (ASAP = MIDI Disklavier de MAESTRO) **et la même partition**. Notre OMR-NED (0,418) surestime donc
   DuET, et nos règles (`meter`, `DUPLE_SPLIT_BPM`, `modulation`) ont été calées sur des sorties « vues ».
2. **Les auteurs avouent la faiblesse que nous avons mesurée.** Leur suivi des premiers temps sur ASAP plafonne à
   **65,6 % de F1** (T4), et la conclusion annonce comme travail futur d'« améliorer la transcription des premiers
   temps » (P§6). Nos mesures doublées viennent de là ; ajouter Beat This! était le bon réflexe.
3. **Rien à régler côté modèle.** Le décodage est un argmax glouton sous contraintes (`model.py:293-321`), sans
   faisceau, température ni n-best. Fenêtres de 32 s + 8 s d'historique, figées dans les poids (`config.py`, vérifiées
   au chargement dans `pipeline.py:56-64`). Un seul jeu de poids est publié (epoch 83), sans variante.
4. **Les leviers sont ailleurs** : (a) la gravure lisible, qui expose une soixantaine de paramètres
   (`readable/config.py`) ; (b) une configuration d'armure validée par les auteurs, livrée mais non activée
   (`docs/engraving-keyfit-val-candidate.json`) ; (c) les logits, qu'on peut contraindre (imposer un chiffrage) ou
   dont on peut tirer des confiances, en enveloppant `constrain()`.
5. **Notre banc ne teste pas le fenêtrage** : nos extraits B font 29–31 s, donc une seule fenêtre DuET. Les longues
   pièces passent par plusieurs fenêtres de 32 s sans chevauchement, et la cohérence entre fenêtres n'est pas mesurée.
6. **Gangqinpu est publié** (HF, v1.0.0, 18 786 paires, accès automatique après acceptation), sous **CC BY-NC-SA 4.0**,
   sans l'audio ni les partitions d'origine (seulement leurs URL).
7. **Licences** : code DuET MIT ; poids **CC BY-NC 4.0, usage commercial exclu en toutes lettres**
   (`docs/LICENSING.md`) ; toutes les données d'entraînement sont NC-SA. Rien d'utilisable commercialement sans
   accord des auteurs.
8. **MUSTER est installable** : le wrapper corrigé `TimFelixBeyer/amtevaluation.github.io`, cité par le README de
   MIDI2ScoreTransformer, est la voie pour comparer nos chiffres aux leurs. Notre rapport v1 (§7) le croyait
   indisponible.

---

## 1. Données

### 1.1 Ce que dit le papier (P§4 « Datasets »)

| Jeu | Rôle dans DuET | Taille citée | Origine du MIDI de jeu | Prétraitement |
|---|---|---|---|---|
| **(n)ASAP** (Peter et al. 2023, extension de ASAP) | train / val / test | test : **59 interprétations** (P§5.1) ; ablations : 39 (P§5.2) | MIDI Disklavier capté (MAESTRO / Yamaha e-Competition) | alignements note à note (n)ASAP ; annotations de temps ASAP |
| **Gangqinpu** (maison) | train / val / test | **18 787 paires** dans le papier, 18 786 dans la fiche (une paire de validation retirée car son audio doublonnait l'entraînement) ; test : sous-ensemble « commun valide » de **79** interprétations (P§5.1), 72 en ablation, 100 pour le suivi de temps (P§5.2) | **Transkun v2** sur l'audio web | voir 1.3 |
| **PERiScoPe** (Borovik et al., SyMuPe, MM 2025), importé via **PianoCoRe** (Borovik, TISMIR 2026) | entraînement seulement (« additional training data ») | non précisée | interprétations collectées sur le web, **transcrites par Transkun v2** (le papier insiste : « reducing differences attributable to the choice of transcription system ») | non décrit dans le papier |

- **Partages** : au niveau de l'œuvre, avec des « work groups » communs aux jeux pour éviter les recouvrements
  (P§4). Le papier précise que cela vaut pour Gangqinpu et (n)ASAP ; **rien n'est dit pour PERiScoPe**, qui
  contient lui-même des interprétations (n)ASAP et ATEPP (fiche PERiScoPe). Le papier ne dit pas si ces parties
  ont été exclues : il ne parle que des interprétations web. **Une fuite d'œuvres de test ASAP via PERiScoPe n'est
  donc pas exclue** (interprétations différentes de la même œuvre).
- **Augmentation** (P§4 « Masking ») : seulement du masquage. Les notes d'une mesure sont masquées avec une
  probabilité de 0,1 (contenu remplacé par un plongement appris, coordonnées RoPE gardées), et l'historique du
  décodeur avec une probabilité de 0,75 (à la Beyer & Dai). **Ni étirement temporel, ni transposition, ni bruit de
  transcription synthétique** ne sont mentionnés. `docs/ARCHITECTURE.md` confirme que la bibliothèque ne contient
  « no … augmentation ».
- **Entraînement** (P§4) : depuis zéro, **50 époques** de 20 000 fenêtres, AdamW, pic du taux d'apprentissage
  2e-4, cosinus avec échauffement sur 5 % des pas, lot de 32 réparti sur 2 GPU. **Écart avec ce qui est publié** :
  les poids publiés sont « epoch83 » (`config.json` : `completed_epochs: 83` ; `docs/VERIFICATION.md`). Rien
  n'établit que ce checkpoint est celui des tableaux. À demander aux auteurs avant de citer leurs chiffres comme ceux
  du modèle que nous utilisons.
- **Fenêtrage à l'entraînement** (P§3.4) : 32 s de nouvelles notes + contexte, avec en préfixe les mesures de la
  **partition de référence** (« teacher forcing »).

### 1.2 Partages exacts, d'après le papier Gangqinpu et la fiche HF

| Source | train | val | test |
|---|---|---|---|
| Gangqinpu | 17 773 | 499 | 514 |
| (n)ASAP v2.1.1 (commit `4097b457…`, lignes de métadonnées) | 955 | 50 | 61 |

- Règle de partage (G§3.5) : « Groups containing the ASAP test pieces used by [Beyer & Dai] are assigned to the test
  set. » Les autres groupes sont répartis entre train, val et test, et un groupe n'est jamais coupé. La fiche HF
  ajoute : « All groups containing ASAP test pieces of MIDI2ScoreTransformer are in test. »
- **Les 14 œuvres de test de MIDI2ScoreTransformer** (`constants.py`, `TEST_PIECE_IDS = [15, 78, 159, 172, 254, 288,
  322, 374, 395, 399, 411, 418, 452, 478]`, piece_id ACPAS) : Bach fugue BWV 846 ; **Beethoven sonate 10-1** ;
  Brahms op. 118/2 ; Chopin Ballade 1 ; Debussy *Reflets dans l'eau* ; Haydn 31-1 ; Liszt *Gondoliera* ; Mozart 12-1 ;
  Prokofiev Toccata ; Rachmaninov op. 23/4 ; Ravel *Ondine* ; Schubert D899/1 ; Schumann Arabeske ; Scriabine
  op. 8/11.
- Le **test « commun valide »** des tableaux ne garde que les interprétations pour lesquelles toutes les méthodes
  sortent un résultat valide : 59 sur 61 pour ASAP, et seulement **79 sur 514** pour Gangqinpu (P§5.1). Le chiffre
  Gangqinpu porte donc sur 15 % du test, sans description des critères d'exclusion.

### 1.3 Construction de Gangqinpu (G§3, fiche HF « Creation »)

- Paires audio + partition collectées sur **gangqinpu.com**. Filtres : audio ≥ 60 s, partition ≥ 32 mesures,
  parties piano seules ; Transkun v2 → MIDI de jeu ; partition (MusicXML converti depuis CCMZ) → MIDI de partition
  (Partitura / SyMuPe) ; alignement **DualDTW** (Parangonar) puis affinage **RAScoP** ; rejet si le taux
  d'insertions ou de suppressions dépasse 10 % ; rejet par un **classifieur « jeu expressif »** (MLP, 8
  descripteurs, p ≥ 0,5) qui écarte les rendus mécaniques. Les temps de la partition sont reportés en temps de jeu,
  avec une confiance par temps. Genre attribué par Qwen-Flash sur les métadonnées, LAION-CLAP en secours.
- Statistiques (fiche) : 1 007,1 h d'audio, 22,6 M notes de jeu (2,9 % interpolées), 15 645 groupes de partitions.
  Genres : **pop 8 353**, classique 3 064, folk 748, jazz 321, rock 80, blues 58, autre 1 651, inconnu 4 511 ;
  titres surtout en chinois.
- Défauts avoués (fiche, « Data notes ») : annotations automatiques ; 1 639 échantillons avec des temps répétés ou
  décroissants ; 3 120 avec au moins un temps au-delà de la fin de l'audio ; 140 330 armures de mesure non
  attribuées. « Future work will focus on manually auditing automatic annotations » (conclusion de G).

### 1.4 Accessibilité réelle

| Jeu | Publié ? | Où | Conditions | Contenu réellement fourni |
|---|---|---|---|---|
| **Gangqinpu v1.0.0** | **Oui** (depuis le 24/10/2026) | `huggingface.co/datasets/Wayne42/gangqinpu` ; code : `github.com/wei-zeng98/gangqinpu` | **Accès soumis à une demande à validation automatique** : compte HF, acceptation de la licence et **deux confirmations, dont l'usage non commercial**. Licence **CC BY-NC-SA 4.0** | Parquet (1,87 Go) : MIDI de jeu (Transkun), MIDI de partition, alignements, temps et premiers temps, notation structurée, partages. **Ni audio ni partitions CCMZ/MusicXML d'origine** : seulement des URL (`tools/download_sources.py`), sans le convertisseur CCMZ d'origine, avec la mention « respect the source site's terms ». Droits des œuvres réservés ; retrait possible sur demande |
| **(n)ASAP** | Oui | `github.com/CPJKU/asap-dataset` (déjà dans `data/asap`) | CC BY-NC-SA 4.0 | MIDI, MusicXML, alignements ; l'audio vient de MAESTRO v2 (CC BY-NC-SA) |
| **PERiScoPe** | Oui | `huggingface.co/datasets/SyMuPe/PERiScoPe` (non soumis à demande d'accès) | CC BY-NC-SA 4.0 + `DISCLAIMER.md` | MIDI de partition et de jeu alignés (ASAP, ATEPP, web transcrit par Transkun V2) |
| **PianoCoRe** | Oui | `huggingface.co/datasets/SyMuPe/PianoCoRe` | CC BY-NC-SA 4.0 | métadonnées et MIDI (100 k à 1 M lignes) |
| Jeu de 148 pièces « engraving project » (réglage de la gravure lisible, `readable/README.md`, `keyfit.py:12-16`) | **Non** | — | — | origine non documentée |

---

## 2. Benchmarks

### 2.1 Métriques et protocole (P§5.1)

- **MUSTER** (Nakamura et al. 2018 ; Hiramatsu et al. 2021) : taux d'erreur de hauteur, notes manquées, notes en
  trop, attaque, fin, et leur moyenne (« Mean »).
- **ScoreSimilarity** (Suzuki 2021 ; Cogliati & Duan 2017) : notes manquées, notes en trop, durée, portée.
- **Ni OMR-NED, ni MV2H, ni TEDn** : nos chiffres ne se comparent pas directement aux leurs.
- **Point de protocole critique** : pour les chiffres du papier, la sortie DuET est sérialisée **directement en
  MusicXML, sans MuseScore** (P§5.1). Elle passe par `duet.export.write_musicxml`, qui écrit « canonical sharp
  spelling, not a prediction » (`export.py:169-174`). **La gravure lisible 1.3.x, que nous utilisons, n'est pas
  évaluée dans le papier** (README, § Outputs : « not the raw metric XML used for the paper's MUSTER/ScoreSimilarity
  evaluation »).
- **Baselines** : MuseScore 4 (import MIDI), HMM de Shibata et al. (configurations J-pop et classique), « Neural beat
  tracking » = **PM2S** (Liu et al. 2022), et **MIDI2ScoreTransformer** (Beyer & Dai 2024). Sur ASAP, **les chiffres
  des baselines sont repris du papier de Beyer & Dai, pas recalculés** (légende de T2). Rubato (réf. [9]) et
  Piano-A2S (réf. [6], des mêmes auteurs) sont cités mais **non comparés**. Pas de chiffre audio → partition (A2S)
  de bout en bout.

### 2.2 Tableau 2 — PM2S, erreurs en %, ↓ (59 ASAP, 79 Gangqinpu)

| Méthode | Hauteur | Manq. | Trop | Attaque | Fin | **Moyenne MUSTER** | SS manq. | SS trop | SS durée | SS portée |
|---|---|---|---|---|---|---|---|---|---|---|
| **ASAP** | | | | | | | | | | |
| MuseScore | 2,41 | 7,35 | 9,64 | 47,90 | 49,44 | 23,35 | 16,17 | 16,74 | 55,23 | 21,87 |
| HMM (J-pop) | 2,09 | 6,38 | 8,67 | 25,02 | 29,21 | 14,27 | 10,80 | 11,39 | 71,38 | – |
| HMM (classique) | 2,11 | 6,47 | 8,75 | 22,58 | 29,84 | 13,95 | 10,74 | 11,28 | 64,73 | – |
| PM2S (Liu) | 2,02 | 6,81 | 9,01 | 68,28 | 54,11 | 28,04 | 17,10 | 17,67 | 66,98 | 6,86 |
| Beyer & Dai | 3,11 | 7,56 | **6,44** | 15,55 | 23,84 | 11,30 | 12,69 | **9,06** | 51,86 | 6,62 |
| **DuET** | 2,69 | 8,78 | 11,70 | **12,34** | **20,59** | **11,22** | 13,16 | 13,70 | **36,46** | **4,98** |
| **Gangqinpu** | | | | | | | | | | |
| MuseScore | 0,81 | 3,45 | 3,26 | 16,09 | 38,80 | 12,48 | 6,03 | 5,63 | 58,90 | 17,98 |
| HMM (J-pop) | 0,65 | 1,78 | 2,19 | 5,75 | 22,43 | 6,56 | 3,08 | 3,18 | 45,36 | – |
| HMM (classique) | 0,65 | 1,87 | 2,28 | 5,11 | 22,88 | 6,56 | 2,94 | 3,04 | 47,40 | – |
| PM2S (Liu) | 0,63 | 1,71 | 1,50 | 15,33 | 40,70 | 11,98 | 3,39 | 2,98 | 63,02 | 6,77 |
| Beyer & Dai | 0,81 | 3,12 | 3,00 | 11,30 | 25,02 | 8,65 | 4,26 | 2,94 | 70,62 | 4,98 |
| **DuET** | 0,68 | 2,08 | 2,87 | **2,54** | **10,01** | **3,64** | **2,77** | **2,37** | **36,22** | **2,80** |

Lecture : le gain sur ASAP est **minime** (11,30 → 11,22) et **plus mauvais en notes manquées et en trop** (8,78 et
11,70 contre 7,56 et 6,44), ce que les auteurs reconnaissent (P§5.1). Le gain est réel sur le rythme (attaque, fin,
durée) et sur la portée. Sur Gangqinpu, donc en domaine pop transcrit par Transkun, l'erreur moyenne est divisée par
1,8 par rapport aux HMM (6,56 → 3,64). Le « strongest baseline » du résumé est HMM sur Gangqinpu et Beyer & Dai sur
ASAP.

### 2.3 Tableau 3 — ablations (39 ASAP / 72 Gangqinpu, moyenne MUSTER en %)

| Variante | ASAP | Gangqinpu | Commentaire des auteurs (P§5.2) |
|---|---|---|---|
| **DuET** (Time–Pitch RoPE / mémoire alternée, masquage 10/75) | **8,68** | **3,07** | |
| Encodeur de notes seul (sans branche trames) | 10,50 | 3,64 | la branche trames aide l'attaque et la fin |
| Index RoPE + IOI | 9,87 | 3,85 | l'encodage temporel bat l'index |
| Time RoPE / alternée | 13,68 | 3,57 | la hauteur aide… |
| Time / mémoire notes | 9,45 | 3,07 | |
| Time / mémoire trames | 10,29 | 3,56 | |
| Time–Pitch / mémoire notes | 9,37 | 3,30 | …mais pas dans toutes les configurations |
| Time–Pitch / mémoire trames | 11,76 | 3,98 | |
| Masquage 0/0 | 10,38 | 3,67 | |
| Masquage 10/0 | 11,07 | 3,63 | sans masquage de l'historique, l'erreur d'attaque explose |
| Masquage 0/75 | 9,62 | 3,18 | |

Attention : 8,68 % (T3, 39 interprétations) et 11,22 % (T2, 59 interprétations) concernent le même modèle sur des
sous-ensembles différents. Les ablations viennent d'une « original ablation suite » plus ancienne (P§5.2).

### 2.4 Tableau 4 — suivi de temps (F1 macro en %, 59 ASAP / 100 Gangqinpu)

| Modèle | ASAP temps | ASAP premiers temps | Gangqinpu temps | Gangqinpu premiers temps |
|---|---|---|---|---|
| **DuET** | 68,01 | **65,55** | 77,34 | 79,94 |
| Suiveur à trames seul | 61,19 | 55,51 | 78,86 | 81,37 |
| Suiveur à double encodeur | 62,89 | 53,97 | 80,24 | 80,73 |
| Time / alternée (meilleur sur Gangqinpu) | 65,73 | 60,45 | **81,24** | **82,50** |

Ce sont des F1 de suivi **sur MIDI** (pas sur audio), et **faibles sur le classique**. Le papier Gangqinpu (T6)
donne en plus des F1 d'étiquettes PM2S (PM2S entraîné sur ASAP+G, test ASAP) : temps 64,9, premiers temps 48,7,
chiffrage (macro-F1) 44,0, armure 30,9. Le classique reste mal résolu sur le plan métrique, pour tout le monde.

### 2.5 Reproductibilité avec ce que nous avons

| Élément | Disponible ? | Remarque |
|---|---|---|
| Liste des 59 interprétations de test ASAP | **Indirectement** : les 14 œuvres de `TEST_PIECE_IDS`, filtrées par `dataset.py` de MIDI2ScoreTransformer avec ACPAS ; liste exacte via la config `asap_reference` de Gangqinpu (soumise à demande d'accès) | 25 des interprétations de test sont dans le sous-ensemble « réel » d'ACPAS, toutes avec audio MAESTRO |
| Test Gangqinpu (514, dont les 79 « communs valides ») | Oui, après acceptation de la licence NC | MIDI Transkun fourni ; l'audio est à récupérer sur gangqinpu.com (question de droits) ; **les critères des « 79 » ne sont pas publiés** |
| MUSTER | **Oui** : `TimFelixBeyer/amtevaluation.github.io` (wrapper corrigé, cité par le README de MIDI2ScoreTransformer) ; ScoreSimilarity : `TimFelixBeyer/ScoreTransformer` | à brancher dans `bench/` (hors de ma mission) |
| Sérialiseur des chiffres publiés | Oui : `duet.export.write_musicxml` | |
| Checkpoint des tableaux | **Incertain** (50 époques dans le papier, epoch83 publié) | |

**Fuite sur notre banc B** (croisement de `bench/common.py` avec `TEST_PIECE_IDS` et ACPAS) :

| Notre extrait | piece_id ACPAS | Dans le test DuET ? | Conclusion |
|---|---|---|---|
| Beethoven sonate 10-1 (op. 14/2), `Hou02M` | **78** | **Oui** | seul extrait propre |
| Bach BWV 862, BWV 858 ; Beethoven 5-1, 16-1 ; Chopin op. 10/12, op. 53 ; Debussy *Pour le piano* 1 ; Liszt S145/2 ; Rachmaninov op. 23/6 ; Schubert D899/4 ; Schumann Toccata | 54, 20, 129, 90, 180, 223, 255, 325, 401, 421, 474/475 | **Non** | dans le train (ou la val., 50 lignes) de DuET, sauf rattachement improbable à un groupe de test par similarité. **Mêmes interprétations, même partition.** Note : la colonne `split = test` d'ACPAS est le partage MAESTRO/PM2S, pas celui de DuET |

Conséquences :
- les écarts de qualité absolus de DuET sur le banc B sont optimistes ; **la comparaison avec Rubato est biaisée
  en notre faveur** (Rubato exclut le test ASAP et n'a pas vu le banc B ; DuET, si) ;
- les gains relatifs de nos règles restent indicatifs, mais `DUPLE_SPLIT_BPM` (calé sur 3 cas, `meter.py:41`) et
  les seuils de `keys.py` ont été réglés sur des sorties d'un modèle qui avait vu ces partitions ;
- **pour un banc propre côté DuET**, prendre les œuvres de test de MIDI2ScoreTransformer qui ont un audio MAESTRO :
  78 (Beethoven 10-1, `Hou02M`), 418 (Schubert D899/1 : `Duepree08M`, `Jin05M`, `Teo06M`), 254 (Debussy *Reflets* :
  `Kleisen11M`, `ParkJH13M`), 399 (Rachmaninov op. 23/4 : `ChenGuang12M`, `WuuE07M`). Ces quatre-là sont aussi en
  test ou validation MAESTRO, donc propres pour Transkun. Si l'on accepte une fuite côté Transkun seul (audio en
  train MAESTRO ; niveau ii : MIDI de référence) : 15, 172, 288, 322, 374, 452, 478.
- Il faudra **plus long que 32 s** pour tester la continuité entre fenêtres (point 3.3).

---

## 3. Gains possibles pour nous

### 3.1 Ce que le modèle expose réellement (code)

| Paramètre | Où | Réglable ? | Ce que nous faisons |
|---|---|---|---|
| Fenêtre 32 s / historique 8 s | `config.py` (`CORE_SECONDS`, `HISTORY_SECONDS`) ; contrôlés au chargement contre `config.json` (`pipeline.py:56-64`) | **Non** (contrat des poids). Le papier parle d'un préfixe de « up to four preceding bars » (P§3.4), le code de **8 s de notes déjà générées** (`pipeline.py:171`, `features.py:111-113`) : écart papier/code | défaut |
| Fenêtres sans chevauchement, partant de t = 0 tous les 32 s | `pipeline.py:164-166` | décaler le MIDI dans le temps suffit à déplacer les coupures | non exploité |
| Plafond de 4 096 notes par fenêtre (40 s) | `config.py` (`MAX_NOTES`), `pipeline.py:182` | non ; au-delà, **exception** | notre `backend=auto` bascule alors **silencieusement sur music21** (`score.py:294-304`) |
| Décodage | `model.py:293-321` (`constrain` : argmax par champ, puis meilleure paire (temps entier, fraction) compatible avec la longueur de mesure prédite) ; `generate_rows` (`model.py:324+`) | **pas de faisceau, de température ni de n-best** ; les logits des 11 champs sont accessibles en enveloppant `constrain` | non exploité |
| Préfixe imposé (`prefix_rows`, `prefix_known`) | `model.generate_rows` | oui en Python : on peut fixer des champs connus | non exploité |
| Probabilités de temps et premiers temps, phase de mesure | `engraving.py:22-72` → `frames.csv` | lecture seule | lu par `meter.py` (`time_to_quarter`), pas comparé à Beat This! |
| Fils | CLI `--threads 4` (`cli.py:49`) | oui | `P2S_DUET_THREADS=1` par défaut (`score.py:39`), justifié par nos mesures |
| TF32 désactivé | `cli.py:75-76` | GPU seulement | sans objet sur CPU |
| Version des poids | `--revision` (`cli.py:45`) | oui | **nous ne figeons pas la révision HF** (`score.py:22,33`) ; la démo, si (`MODEL_REVISION`, `demo/app.py:32`) |
| Variantes de modèle | HF `Wayne42` : **un seul modèle** (`Wayne42/DuET`, 107 M paramètres FP32, `sha 27e1ed4`) | — | — |

### 3.2 Gravure lisible (`readable/config.py`) : paramètres exposés que nous n'utilisons pas

Nous passons seulement `DUET_PRESETS` (`polish.py:31-50` : octaves, clés, tempo, nuances, `duple_bias`) et nous
remplaçons `keyfit.propose` à la volée (`keys.py:156-181`). Le reste vaut les défauts. Les plus pertinents pour nos
défauts mesurés :

| Paramètre (défaut) | Ligne | Rapport avec nos défauts |
|---|---|---|
| **`key_switch` 10 → 20, `key_model_cost` 0,05 → 0,025** : configuration « validée » des auteurs | `docs/engraving-keyfit-val-candidate.json` ; README de la gravure, dernière § ; `keyfit.py:12-16` (« A larger switch cost gives fewer changes (better key agreement, slightly worse spelling) ») | même cible que notre règle `modulation` (armures fantômes). **Jamais testée chez nous** |
| `key_per_fifth` 0,3, `key_borrowed_share` 0,3, `key_borrowed_max_bars` 24 | `config.py:121-124`, `keyfit.py:71-92` (`guard`) | emprunts sans modulation ; recoupe `keys.stabilize` |
| `spelling_window` 2, `spelling_w_key` 1, `spelling_w_line` 3, `spelling_passes` 2, `spelling_review_margin` 1,5 | `config.py:125-132` | régression Schumann (orthographe dans une modulation sans changement d'armure, rapport v2 §4) |
| `grid_count_max` 1 (« larger changes hurt ») ; `gap_support_margin` 0,3 ; `half_bar_*` | `config.py:18-37` | ces réglages **ne peuvent pas** corriger un niveau métrique ×2 : la correction par les trames est limitée à ±1 temps par intervalle. Cela explique que notre second passage avec MIDI étiré soit nécessaire |
| `retime_outliers`, `roll_from_timing` (désactivés : « evaluation: net harmful / off is better ») | `config.py:40,51` | à laisser désactivés |
| `auto_chords`, `chord_split_ms` 15 ms | `config.py:105,116` | non exposés en CLI ; `auto_chords` est actif par défaut |
| `auto_runs`, `auto_gliss` (et seuils `gliss_*`) | `config.py:103-115` | les signalements `grace` de Liszt (rapport v1 §4.5) passent par là |
| `min_note_dur` 0,25 temps | `config.py:54` | densité de doubles croches ; aucune triple croche observée |
| `write_review` | `config.py:133` | actif |

### 3.3 Écarts concrets entre notre appel et ce que font ou recommandent les auteurs

1. **Gravure évaluée ≠ gravure utilisée** : les chiffres publiés sortent du sérialiseur brut ; la gravure lisible est
   réglée sur un jeu privé de 148 pièces (orthographe 94,8 → 97,4 %, armure 67 → 77 %, `readable/README.md` § 2). Nous
   n'avons **aucune mesure indépendante** de ce que la gravure apporte ou retire sur notre banc.
2. **Configuration d'armure candidate non utilisée** (voir 3.2). Nous avons écrit `modulation` (`keys.py`) sans
   comparer avec `key_switch=20`.
3. **Remplacement de `keyfit.propose` à la volée** (`keys.py:164-180`) : fragile. Le module gravure est une copie
   synchronisée d'un projet amont (`tools/sync_duet.py`, `readable/README.md` § 1) et a changé de version 8 fois en
   novembre (git log). Figer le commit DuET et la révision HF.
4. **Étirement du MIDI** (`meter.py:167-177`) : hors distribution d'entraînement (aucune augmentation de tempo,
   P§4), et il **déplace les coupures de fenêtres** (32 s de temps étiré). Pour les extraits de 30 s, sans effet
   (une seule fenêtre) ; pour les longues pièces, non mesuré.
5. **Beat This! vs trames DuET** : T4 montre que les premiers temps de DuET sur classique sont faibles (65,6 % F1).
   Notre règle `meter` compare Beat This! à la *partition* DuET. Une autre voie existe : **remplacer ou mélanger les
   colonnes de `frames.csv`** (`p_any_beat`, `p_downbeat`, `bar_phase`) par l'activation de Beat This! avant
   `write_readable_musicxml`, que nous appelons déjà directement dans `score.py:94-103`. Gain limité par
   `grid_count_max` (±1 temps par intervalle), mais utile pour les décalages de phase et les mesures incomplètes.
6. **Audio** : nous passons l'audio en **mono** (`ingest.py:128`, `-ac 1`) ; DuET garde les canaux d'origine
   (`audio.py:176-192`) et la démo force la **stéréo** (`demo/app.py`, `-ac 2`). Le reste de l'appel à Transkun est
   identique (`transcribe.py:84` = `audio.py:207-212`). Probablement neutre, à vérifier une fois sur le banc A.
7. **Pédale** : DuET lit le CC64 (OU logique sur les canaux, `midi.py:66-69`) et en fait deux canaux de trames
   (P§3.2). Transkun l'écrit (`Data.writeMidi`), et notre `stretch_midi` met bien les CC à l'échelle : conforme.
   Ne **jamais retirer la pédale** du MIDI avant DuET.
8. **Correspondance un pour un** (P§3.1 : « excludes note insertion, deletion, and many-to-one ornament
   reduction ») : chaque fausse note de Transkun devient une note écrite, et les trilles ne sont pas réduits. C'est la
   cause avouée des fortes erreurs « notes en trop » (T2, ASAP : 11,70 %). Contournement non proposé par les auteurs ;
   piste : filtrer avant DuET les notes « fantômes » (courtes, faible vélocité, couvertes par une note de même hauteur).
9. **Plafond de 4 096 notes** : au-delà, repli music21 silencieux. Signaler le repli dans `review.json` ou découper
   plus finement.
10. **Révision HF non figée** (voir 3.1).

### 3.4 Limites avouées et travaux futurs (papier)

- P§3.1 : pas d'insertion, de suppression ni de réduction d'ornements ; l'orthographe, les ligatures et les liaisons
  sont déléguées à MuseScore dans le papier (le dépôt les a depuis internalisées).
- P§5.1 : notes manquées et en trop plus nombreuses que chez plusieurs baselines sur ASAP.
- P§5.2 : les effets du RoPE hauteur et de la mémoire « dépendent du jeu et de la métrique » ; ajouter la branche
  notes **baisse** le F1 des premiers temps du suiveur ; certains masquages donnent un meilleur F1 de temps.
- P§5.3 : « visual simplicity alone does not establish transcription accuracy ». DuET régularise vers un 4/4
  simple, ce qui va dans le sens de nos mesures doublées ou fusionnées.
- **P§6, travaux futurs** : « improve downbeat transcription accuracy, and extend evaluation to broader musical
  styles ». Pour Gangqinpu : audit manuel des annotations (conclusion de G).
- `docs/VERIFICATION.md` : « full-piece CPU performance was not benchmarked » ; numérique vérifié en FP32 CUDA
  seulement.

---

## 4. Licences

| Élément | Licence | Usage commercial | Source exacte |
|---|---|---|---|
| Code DuET (`duet-score` 0.1.0) | **MIT** | **Oui**, avec maintien de la notice | `LICENSE` ; `docs/LICENSING.md` § Code : « This permits commercial use of the code » |
| Poids DuET epoch83 (`Wayne42/DuET`) | **CC BY-NC 4.0** | **Non**, explicitement : « Commercial use of the weights is not permitted under this license » ; « Commercial permission for the code does not grant commercial permission for the weights » | `LICENSE-MODEL` ; `docs/LICENSING.md` § Model weights ; tag HF `license:cc-by-nc-4.0` |
| Nuance | « Noncommercial use is not limited exclusively to academic research » ; obligations : créditer, nommer « DuET epoch83 », lien vers la licence, signaler les modifications | | `docs/LICENSING.md` |
| Réserve des auteurs | les licences « do not resolve upstream training-data copyright, database-right, or contractual questions » | | `docs/LICENSING.md` § Distribution |
| Gravure lisible (`readable/`) | MIT (dans le dépôt) | Oui | idem code |
| Gangqinpu (annotations, MIDI, alignements) + poids du classifieur | **CC BY-NC-SA 4.0** ; code MIT, sauf le convertisseur CLAP sous Apache-2.0 | **Non** ; l'accès exige de confirmer l'usage non commercial ; droits des œuvres, enregistrements et partitions réservés | fiche HF, « License and removal requests » |
| (n)ASAP, MAESTRO | CC BY-NC-SA 4.0 | Non | `data/asap/LICENSE.md` |
| PERiScoPe, PianoCoRe | CC BY-NC-SA 4.0 (+ `DISCLAIMER.md` pour PERiScoPe) | Non | fiches HF SyMuPe |
| Transkun 2.0.1 (code et poids livrés dans la wheel) | MIT (dépôt) ; entraîné sur MAESTRO (NC-SA) | code oui ; statut des poids : voir doc 01 | `THIRD_PARTY_NOTICES.md` |
| MuseScore 4.6.5 (démo seulement) | GPL | non concerné (nous utilisons Verovio) | `THIRD_PARTY_NOTICES.md` |
| Démo HF Space | MIT (fiche du Space) | — | `cardData.license` |
| Papier arXiv | licence de distribution non exclusive arXiv | citation seulement | page arXiv |

**Conclusion licences** : pour un produit commercial, la seule voie avec DuET est une **licence commerciale négociée
avec les auteurs** (NUS, `w.zeng@u.nus.edu`, `dcswangy@nus.edu.sg`) pour les poids, ou un **réentraînement** de
l'architecture (code MIT) sur des données sous licence commerciale : aucune des données d'entraînement actuelles ne
l'est. Le code d'inférence publié ne contient **ni boucle d'entraînement, ni pertes, ni augmentation**
(`docs/ARCHITECTURE.md`). Réentraîner, c'est donc réécrire tout cela à partir de P§3–4 (pertes éq. 5–7, masquage,
hyperparamètres).

---

## 5. Gains à tester, par priorité

Effort : S = moins d'une demi-journée, M = 1 à 3 jours, L = plus d'une semaine. Impact estimé sur la qualité perçue
ou sur la fiabilité de nos mesures.

| # | Action | Effort | Impact | Justification |
|---|---|---|---|---|
| 1 | **Banc B « propre » pour DuET** : ajouter les œuvres de test de MIDI2ScoreTransformer avec audio MAESTRO (78, 418 ×3, 254 ×2, 399 ×2 ; puis 172, 322, 374, 452…), dont des extraits **> 64 s** pour couvrir 2 ou 3 fenêtres ; refaire l'ablation `meter` / `modulation` / `enharmonic` dessus | S–M | **Élevé** (validité de tous nos chiffres) | §2.5 : 11/12 extraits sont dans le train de DuET ; les règles sont calées sur des données vues |
| 2 | **Configuration d'armure candidate des auteurs** (`key_switch=20`, `key_model_cost=0.025`), seule puis combinée avec `modulation` et `enharmonic` | **S** (une option de config) | Moyen | §3.2 ; même cible que `modulation`, validée par les auteurs, jamais testée |
| 3 | **Chiffrage imposé par les logits** : envelopper `model.constrain` pour restreindre `meter_numerator`, `meter_denominator` et `bar_length` à l'hypothèse de Beat This! (ex. 3/4), au lieu d'étirer le MIDI | M | **Élevé** sur les cas non corrigés (Beethoven op. 10/1 lu en 4/4, Liszt 6/8 → 9/8) | `model.py:293-321` ; l'autorégression propage le chiffrage imposé ; l'étirement n'amène pas DuET au 3/4 (rapport v2 §4) |
| 4 | **Confiances DuET → `review.json`** : marge softmax des champs `bar_length`, `meter_*`, `key_signature`, `onset_*` par note ou par mesure, plus le nombre de conflits de mesure `bar_metadata_conflicts` (`assembly.py:35-45`, déjà dans `report.json`) | M | Moyen–élevé (relecture ciblée ; signalement `meter` natif) | aujourd'hui DuET ne signale pas ses erreurs de mesure (rapport v1 §4.1) |
| 5 | **Brancher MUSTER** (`TimFelixBeyer/amtevaluation.github.io`) et ScoreSimilarity dans `bench/`, sérialiseur brut `export.write_musicxml` vs gravure lisible | S–M | Moyen (comparabilité avec le papier ; mesure de l'apport de la gravure) | §2.1, §3.3.1 |
| 6 | **Réglage de l'orthographe** (`spelling_w_line`, `spelling_window`, `spelling_passes`) sur la régression Schumann et les signalements `spelling` | S | Faible–moyen | §3.2 ; rapport v2 §4 |
| 7 | **Figer les versions** : `--revision 27e1ed4…` (HF) et commit DuET `ba5a214` ; test qui échoue si `keyfit.propose` change de signature | **S** | Moyen (robustesse) | §3.3.3, §3.1 |
| 8 | **Repli music21 visible** (fenêtre > 4 096 notes ou échec DuET) : signalement haute priorité dans `review.json` | S | Faible (rare) mais évite une partition dégradée silencieuse | `config.py` `MAX_NOTES` ; `score.py:294-304` |
| 9 | **Frames Beat This! injectées dans `frames.csv`** avant la gravure (mélange avec `p_any_beat` / `p_downbeat`) | M | Faible–moyen (phase de mesure et levées ; pas de ×2, plafonné par `grid_count_max`) | §3.3.5 ; T4 |
| 10 | **Augmentation au test par décalage des fenêtres** (MIDI décalé de 0 / 8 / 16 / 24 s, choix par accord avec Beat This! ou vote par mesure) | M | Inconnu (longues pièces seulement) ; coût CPU ×4, alors que le RTF est déjà ≈ 1,1 | §3.1 ; continuité entre fenêtres non testée |
| 11 | **Filtre des notes fantômes de Transkun** avant DuET (courtes, faible vélocité, doublons de hauteur) | S | Incertain ; à mesurer sur F1 notes + OMR-NED | §3.3.8 ; T2 (notes en trop) |
| 12 | Mono vs stéréo à l'ingestion (une passe du banc A) | S | Très faible probablement | §3.3.6 |
| 13 | **Gangqinpu test (514 MIDI Transkun)** comme banc pop interne, propre pour DuET (non commercial ; audio à ne pas re-télécharger sans clarifier les droits) | M | Moyen (domaine cible des reprises YouTube) | §1.4 |
| 14 | Demander aux auteurs : checkpoint des tableaux (50 vs 83 époques), liste des 79 « communs valides », recouvrement PERiScoPe / test ASAP, **conditions d'une licence commerciale des poids** | S (un courriel) | Élevé pour la décision produit | §1.1, §4 |
