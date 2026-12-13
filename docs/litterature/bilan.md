# Bilan de la revue de littérature — ce qui manque à piano2score (13/12/2026)

Sources : 118 références (`index.md`), 32 fiches (`fiches/`). Renvois aux fiches sous la forme `[id]`. « T2 » =
tableau 2 de l'article ; « P§ » = section. **NV** = non vérifié. Nos chiffres : `bench/results/rapport.md` (v1) et
`rapport-v2.md` (v2).

## 0. En bref

Notre transcription audio → MIDI est au niveau de l'état de l'art (banc A : F1 attaques 0,986). **Tout l'écart est dans
la conversion vers la partition** : avec le MIDI de référence au lieu de Transkun, notre OMR-NED reste à 0,550 (v1,
lignes 55-56), exactement ce que Rubato observe pour M2ST (MIDI oracle 69,3 vs 69,1, [rubato-2026] T2). Les cinq
manques principaux, avec la piste associée :

| # | Manque (défaut connu) | Cause établie par la littérature | Piste prioritaire | Licence |
|---|---|---|---|---|
| 1 | **Mètre et premiers temps** (3/4 lu 4/4, 6/8 → 9/8, mesures doublées) | Premiers temps faibles partout sur le classique : DuET 65,6 F1 sur MIDI [duet-2026] T4, Beat This! 61-65 sur ASAP [murgul-2025] T7, [rubato-2026] T3. Premiers temps oracle = −8,8 points d'OMR-NED [rubato-2026] T2 | Décodage métrique structuré sur les activations Beat This! (grille de tatums [explorethis-2026], phase de mesure [musicaltime-2026]) puis quantification conditionnée par la grille [wachter-2026] | MIT (Explore This!, MusicTimeA2S) ; modèle maison |
| 2 | **Orthographe et armure** (armure d'édition Schubert, régression Schumann, armures fantômes) | DuET écrit des dièses « canoniques » et délègue l'orthographe ([duet-2026] P§3.1) ; l'armure reste dure pour tous (EngravingGNN 50,5 % sur le romantique [engravinggnn-2025]) | **PSE** après la pose des barres : 97,5-99,5 % d'orthographe sur piano classique, armure 79-100 % [pse-2026] T2 | GitLab Inria, licence NV (sinon réimplémenter l'algorithme publié) |
| 3 | **Ornements écrits note à note, notes en trop** | DuET est un-pour-un : ni suppression ni fusion d'ornements (P§3.1) ; notes en trop 11,70 % vs 6,44 % pour M2ST sur ASAP [duet-2026] T2 | Convertisseur plusieurs-pour-un type M2ST (trille F1 54,6, appoggiature 27,8 [m2st-2024] T4), entraîné avec la recette « partitions non appariées » sur PDMX | M2ST sans licence (interne) ; PDMX CC-0 |
| 4 | **Voix en polyphonie dense** | Les convertisseurs de bout en bout traitent mal les voix (VoiceER suit l'OMR-NED [dualeval-2026]) | GNN de voix/portées `piano_svsep` [clusterseparate-2024] après quantification | **MIT** |
| 5 | **Licences NC et banc contaminé** | Poids DuET CC BY-NC ; données d'entraînement de tous les convertisseurs récents NC ([pianocore-2026], [gangqinpu-2026]) ; 11/12 pièces du banc B dans l'entraînement de DuET et ASAP dans celui de Beat This! `final0` | Pré-entraînement **symbolique** sur PDMX (CC-0) + rendu synthétique (section 4) ; banc sans fuite ATEPP + métrique d'écoute CLEWS [dualeval-2026] | PDMX CC-0 ; code Dual Eval MIT |

Vitesse (RTF 1,08) vient ensuite : Transkun représente 48 s sur 65 s (v1, l. 126) ; les pistes sont en 2.6.

## 1. Où nous en sommes, comparé à l'état de l'art

| Étape | Notre composant | Notre chiffre | Meilleur publié comparable | Commentaire |
|---|---|---|---|---|
| 1 AMT | Transkun V2 (pip, KeyOff) | F1 attaque 0,986 (banc A) | Transkun V2 98,32 sur MAESTRO [transkun-2024] T2 ; YourMT3+ 96,98 [yourmt3plus-2024] | État de l'art. Robustesse hors studio non mesurée chez nous ([edwards-2024]). |
| 2 temps | Beat This! `final0` | chiffrage 11/12 (v2) | premiers temps 61-65 F1 sur ASAP pour tous | Banc optimiste : ASAP dans l'entraînement de `final0` [beatthis-2024]. |
| 3 MIDI → partition | DuET | OMR-NED 0,418 (v2) ; MUSTER non mesuré | MUSTER : DuET 11,22, M2ST 11,30, Online PM2S 12,65 sur ASAP ; OMR-NED : Rubato 64,3 (ASAP, n = 102) | Bancs non comparables (nos 12 extraits de 30 s, fuite DuET). |
| 4 règles | maison | armure 11/12, mesures 10/12 (v2) | EngravingGNN, PSE, piano_svsep | Les meilleures briques publiées sont des modèles ou des algorithmes, pas des règles ad hoc. |
| 5 gravure | Verovio | — | — | Pas de littérature récente sur la gravure de la pédale. |
| éval. | OMR-NED, MV2H | — | Dual Eval : OMR-NED + CLEWS validés sur 106 auditeurs | MUSTER et ScoreSimilarity disponibles (wrappers de Beyer). |

## 2. Manques par étape et par défaut connu

### 2.1 Mètre et pulsation (6/8 vs 9/8, 3/4 vs 4/4)
- **Constat.** Aucun système ne dépasse ≈ 65-68 F1 de premiers temps sur le classique, audio ou MIDI ([rubato-2026] T3 :
  Beat This! 64,9, Rubato DBD 65,2, TAST 67,8 ; [duet-2026] T4 : 65,6 ; [murgul-2025] T7 : MIDI seul 27,8). Les erreurs
  typiques sont le doublement/la moitié de tempo et la phase de mesure ([pm2s-2022], [beatthis-2024]).
- **Ce que nous ne faisons pas.** (a) Décoder explicitement le nombre de temps par mesure à partir des activations : la
  grille de tatums → temps → mesure d'Explore This! le fait avec un « bar pointer » borné (≤ 4 tatums/temps, ≤ 7
  temps/mesure) [explorethis-2026] ; CASM gère les ambiguïtés double/moitié [index : casm-2026]. (b) Utiliser une phase
  de mesure continue comme contrainte [musicaltime-2026] (F-mètre 0,318 vs 0,143 pour Beat This! + Piano-A2S).
  (c) Conditionner la quantification par la grille (T5 de 2 couches, 1/12 de temps) [wachter-2026] ; DuET infère son
  propre mètre et régularise vers le 4/4 (P§5.3). (d) Augmenter les mètres rares (3/4, 6/8, 9/8) à l'entraînement
  [index : skipthatbeat-2025].
- **Mesure manquante.** Faire tourner notre chaîne avec les premiers temps annotés d'ASAP (oracle) pour chiffrer le
  plafond, comme Rubato T2 (−8,8 points pour Piano-A2S).

### 2.2 Orthographe des altérations et armure globale
- DuET exporte des « canonical sharp spellings » ; l'orthographe vient du module `readable` (réglé sur 148 pièces
  privées : 94,8 → 97,4 %, cf. `04-duet-lecture.md`). PSE atteint 97,5-99,5 % sur piano classique et une armure
  globale de 79-100 % [pse-2026] T2, sans apprentissage, à partir des hauteurs et des barres.
- EngravingGNN prédit orthographe (93,5-96,3 %) et armure (50,5-80,6 %) jointes avec voix et portée
  [engravinggnn-2025] : l'armure reste le maillon faible, ce qui relativise notre 11/12.
- Rubato orthographie mieux certaines tonalités (Schubert, v1 l. 68) car sa cible InterMo contient l'armure par mesure
  (`|3/4k-4`) [rubato-2026] : idée transposable dans un convertisseur maison.

### 2.3 Voix en polyphonie dense
`piano_svsep` (MIT, modèles fournis) gère les voix homophoniques et les voix croisant les portées
[clusterseparate-2024] ; EngravingGNN obtient voix F1 90,6 sur le romantique. Nous n'utilisons ni l'un ni l'autre.

### 2.4 Ornements et notes d'agrément
Contrainte structurelle de DuET (un-pour-un, P§3.1). Seul M2ST publie une sortie plusieurs-pour-un (trille F1 54,6,
appoggiature 27,8, staccato 18,2) [m2st-2024] T4 ; Rubato TAST écrit la partition « telle qu'écrite » donc fusionne
implicitement. Personne ne publie de modèle spécialisé « détection de trille dans un MIDI de jeu » : piste maison
possible (classifieur de motifs d'alternance rapide avant DuET, avec remplacement par un signe de trille).

### 2.5 Fins de notes, notes tenues et pédale
- La convention **KeyOff** (fins aux relâchés de touche, pédale à part) améliore l'OMR-NED en aval d'environ 1,5 point
  par rapport à PedOff [rubato-2026] App. B.1, T5. Notre checkpoint pip « V2 No Pedal Ext » est KeyOff : à conserver.
- Le CC64 a un pic à la valeur 64 : binariser à 64 est fragile (App. B.1) ; DuET lit le CC64 par OU logique.
- **Pédale non gravée** : aucun article lu ne traite la notation de la pédale (signes Ped./*) à partir de l'AMT. Les
  briques existent (intervalles de pédale Transkun : F1 ≈ 86 [transkun-2024] ; profondeur de pédale [index :
  pedaldepth-2025]) ; il manque une règle de gravure (fusion avec les changements d'harmonie, seuil de durée).
- Plafond : même avec un alignement parfait, l'accord notes jouées ↔ partition plafonne à 93,4 F1 (arpèges, écarts
  d'interprète) [rubato-2026] App. B.2 — une partie des « notes en trop » est irréductible.

### 2.6 Vitesse sur CPU (RTF 1,08)
- Transkun ≈ 74 % du temps (v1 l. 126-131). Pistes : export ONNX + int8 (code MIT) ; découpage parallèle ; pré-passe
  légère pour l'aperçu (Harmonica nano : 26,3 k paramètres, 1 622× temps réel [harmonica-2026], pas de code).
- Beat This! `small0` (≈ 2 M paramètres, F1 encore état de l'art [beatthis-2024] §5).
- Étape 3 : un convertisseur distillé et causal tourne à 1,75 ms/note sur M1 pour une moyenne MUSTER de 12,65
  [onlinepm2s-2026] T1 ; Wachter utilise un T5 de 2 couches (d = 128) [wachter-2026]. DuET (107 M, RTF 0,25-0,43)
  est surdimensionné pour du CPU.

### 2.7 Évaluation
- Notre banc B est contaminé deux fois (DuET et Beat This!). Bancs sans fuite disponibles : ATEPP (Rubato T2,
  n = 1 495 ; Dual Eval, 230 enregistrements YouTube réels) ; test Beyer pour comparer en MUSTER.
- MUSTER moyen est trompeur : ses sous-scores divergent (VoiceER/HandER suivent l'OMR-NED ; MeanER/OnsetER suivent
  l'écoute) [dualeval-2026]. Ajouter **CLEWS** (meilleure corrélation aux humains, peu coûteuse).
- Fixer le niveau de détail de `musicdiff` pour l'OMR-NED [smb-2025].

## 3. Idées et techniques non exploitées

1. **Entraînement sur partitions non appariées** (entrée « substitut » + jeton de conditionnement) : 10 k partitions
   ≈ passer de 100 à 822 paires appariées [m2st-2024].
2. **Rendu expressif de partitions libres** pour fabriquer des paires (Rubato : 2 071 h de PDMX rendu ; Piano-A2S,
   MusicTimeA2S : synthétique seul transfère au réel) [rubato-2026], [pianoa2s-2024], [musicaltime-2026].
3. **Augmentation audio réaliste** (égaliseur, bruit SNR 17,5-25 dB, ±10 cents, réverbération) [edwards-2024] ;
   variantes PianoPoet [pianopoet-2026] et Transkun (±20 cents, IR) [transkun-2024].
4. **Distillation hors ligne → petit modèle** pour l'étape 3 [onlinepm2s-2026].
5. **Cible avec en-tête de mesure explicite** (chiffrage + armure par mesure) [rubato-2026].
6. **Confiance par mesure** exportée vers la revue humaine (cf. `04-duet-lecture.md`) — la littérature ne l'évalue pas,
   mais la variance entre modèles/graines est un signal gratuit.
7. **Simplification à difficulté contrôlée** en option produit [simplification-2025] (présentation).
8. **Données web à grande échelle par synchronisation audio-partition** (MuScriptor : 11 000 h ; Gangqinpu : pipeline MIT)
   [muscriptor-2026], [gangqinpu-2026].

## 4. Modèle fondation : verdict

Question : « un modèle fondation multi-instrument, où ce qu'on perd en difficulté de tâche on le regagne en quantité de
données, est-il viable ? » Réponse courte : **non au niveau audio pour améliorer le piano ; oui, et c'est
probablement notre meilleur pari, au niveau symbolique (MIDI → partition).**

### 4.1 Ce que disent les chiffres
| Constat | Chiffre | Source |
|---|---|---|
| Mélanger les instruments **dégrade** légèrement le piano (domaine riche) | MAESTRO attaque+fin F1 0,84 → 0,80 (−5,3 %) ; aide les jeux pauvres (jusqu'à +263 %) | [mt3-2022] T2 |
| Meilleur multi-instrument ouvert reste sous le spécialiste piano | YourMT3+ 96,98 vs 97,44 (spécialiste cité) et 98,32 (Transkun) ; MAPS non vu 87,88 vs 88,40 | [yourmt3plus-2024] T2, [transkun-2024] |
| Rendements décroissants de la taille | ×22 paramètres (60 M → 1,3 B) : +5,5 points F1 attaque | [muscriptor-2026] T4 |
| Le gain vient des **données réelles alignées**, pas du synthétique seul | synthétique seul 26,1 → + 11 000 h réelles 52,5 → + RL 60,4 ; synthétique utile surtout avec peu de réel | [muscriptor-2026] T1, fig. 4 |
| Encodeurs auto-supervisés : pas mieux que le mel | MERT 48,5 vs mel 52,4 ; Encodec 39,7 | [muscriptor-2026] T5 |
| … sauf en régime pauvre | MAPS, 10 % des données : 0,59 → 75,0 F1 note avec SoniDo ; 100 % : +1,3 point seulement | [sonido-2025] T4 |
| Le non apparié comble une partie de l'écart | 1,6 h appariée : 66,9 → 75,5 avec 100× non apparié (supervisé complet : 87,4) ; ajoute un instrument sans étiquettes | [nosupervision-2026] T1-T3 |
| Transfert piano → violon inutile avec 30 h de violon | entraînement de zéro ≥ affinage depuis le piano | [index : violintl-2025] (résumé) |
| Synthétique : la couverture de timbres compte plus que le réalisme des partitions | — | [index : randomized-2026] (résumé) |
| **Symbolique** : les partitions non appariées valent des paires | 10 k partitions ≈ +722 paires ; sans augmentation, MUSTER 35,30 vs 11,30 | [m2st-2024] |
| **Symbolique** : PDMX rendu = meilleur A2S publié | 2 071 h de PDMX synthétisé ; OMR-NED 64,3 ASAP vs 69,1 pour la meilleure cascade | [rubato-2026] T2 |
| **Symbolique** : la richesse de notation aide les modèles | MusicXML > MIDI et ABC en compréhension, PDMX 254 k partitions CC-0, modèles de 20 M | [mxltok-2026] |
| Analogie Whisper (680 000 h faiblement supervisées → robustesse hors domaine) | côté musique, l'équivalent est la synchronisation audio-partition à grande échelle (MuScriptor) ou la transcription massive (Aria-MIDI : 100 k h) | [index : whisper-2022] (non lu), [muscriptor-2026], [ariamidi-2025] |

### 4.2 Interprétation
- **Niveau audio.** Le piano solo dispose déjà de données alignées exactes (MAESTRO, Disklavier) ; notre AMT est à
  0,986 F1 et n'est plus le goulot (oracle MIDI = même OMR-NED). Un modèle multi-instrument n'y gagne rien et peut y
  perdre ; il coûte un GPU à l'inférence (1,3 B) et ses poids publiés sont NC (MuScriptor CC BY-NC, YourMT3+ GPL).
  L'échelle audio est utile **pour d'autres instruments** (cf. `docs/recherche/05-multi-instrument.md`, cohérent avec
  ce bilan) et pour la robustesse (Whisper), qu'on obtient à moindre coût par augmentation [edwards-2024].
- **Niveau symbolique.** Les conventions de notation (barres, ligatures, orthographe, armure, voix, ornements) sont
  largement indépendantes de l'instrument ; les partitions **libres** abondent (PDMX : 254 k partitions CC-0 ; corpus
  MuseScore domaine public : 58 646 utilisés par M2ST) alors que les paires interprétation-partition sont rares
  (ASAP ≈ 1 000 interprétations, NC). C'est exactement le régime où le pré-entraînement paie (régime pauvre en paires,
  [sonido-2025], [nosupervision-2026], [m2st-2024]). C'est aussi l'étape où se trouve tout notre écart et notre
  problème de licence.

### 4.3 Ordres de grandeur de coût
| Niveau | Données | Calcul | Faisable par une petite équipe ? |
|---|---|---|---|
| Audio, multi-instrument, type MuScriptor | 11 000 h réelles alignées (internes) + 1,45 M MIDI | non publié ; 1,3 B paramètres → ordre de 10⁴ h GPU (**estimation**) | Non (données introuvables en licence libre) |
| Pseudo-étiquetage audio massif | 100 k h transcrites | 765 h H100 pour transcrire + ≈ 5 000 h A100 de séparation [ariamidi-2025] | Oui en calcul, mais NC si on garde leurs sorties ; utile pour du MIDI de jeu, pas des partitions |
| Symbolique : pré-entraînement partitions | PDMX 254 k partitions (≈ 10⁹ jetons, **estimation**) | modèles de 20-100 M : 10² à 10³ h GPU (**estimation**, à partir des tailles MxlTok / M2ST) | **Oui** |
| Symbolique : paires synthétiques par rendu | PDMX piano rendu en MIDI expressif (VirtuosoNet, ou perturbations temporelles) | négligeable pour le MIDI ; audio seulement si A2S | Oui |

### 4.4 Expérience minimale pour tester l'hypothèse
1. **Données.** PDMX complet (tous instruments) et PDMX piano seul, converties en paires (MIDI « jouable » → partition)
   par perturbations temporelles/vélocité et, si possible, rendu expressif ; tokeniseur MusicXML (MxlTok ou cible M2ST).
2. **Modèles.** Même convertisseur (≈ 50 M, encodeur-décodeur type M2ST, sortie plusieurs-pour-un) : (A) pré-entraîné
   tous instruments, (B) pré-entraîné piano seul, à budget de calcul égal ; puis affinage sur 1 %, 10 %, 100 % des
   paires réelles disponibles (ASAP train, usage de recherche interne).
3. **Évaluation.** Test sans fuite (ATEPP / test Beyer) en OMR-NED, MUSTER par sous-score, CLEWS ; comparer à DuET.
4. **Critère.** L'hypothèse « l'échelle multi-instrument compense » est validée si A ≥ B, surtout à 1-10 % de paires, et
   si A ≈ DuET à 100 %. Budget : ≈ 1-2 semaines-GPU (une L40S / A100) et 3-4 semaines-ingénieur.
5. Bénéfice secondaire certain : un convertisseur dont les poids ne dépendent d'aucune donnée NC au pré-entraînement
   (l'affinage sur ASAP resterait à remplacer par des paires synthétiques ou acquises).

## 5. Pistes classées

Impact : 1 = qualité de transcription, 2 = qualité de présentation, 3 = vitesse, 4 = multimodalité. Effort : S
(≤ 1 sem.), M (2-4 sem.), L (> 1 mois).

| Rang | Piste | Impact | Effort | Licence | Fiches |
|---|---|---|---|---|---|
| 1 | Décodage métrique structuré (tatums → temps → mesure) sur activations Beat This!, choix du chiffrage par cohérence de phase | 1, 2 | S | MIT | explorethis-2026, musicaltime-2026 |
| 2 | PSE pour orthographe + armure après les barres | 2 | S | NV (sinon réimplémentation, M) | pse-2026 |
| 3 | `piano_svsep` pour voix/portées | 2 | S | MIT | clusterseparate-2024 |
| 4 | Banc propre : ATEPP + test Beyer, MUSTER/ScoreSimilarity, CLEWS ; mesure oracle (MIDI et premiers temps) | (mesure de 1-2) | S | MIT (outils) ; données NC usage interne | dualeval-2026, smb-2025, m2st-2024 |
| 5 | Réglages DuET sans réentraînement (`key_switch`, `constrain()` au chiffrage choisi, confiances) | 2 | S | poids NC | duet-2026 |
| 6 | Beat This! `small0` + ONNX/int8 de Transkun + découpage parallèle | 3 | S-M | MIT | beatthis-2024, transkun-2024 |
| 7 | Convertisseur maison pré-entraîné sur PDMX (section 4.4), plusieurs-pour-un, avec en-tête mesure/armure | 1, 2 (+ licence) | L | PDMX CC-0 | m2st-2024, rubato-2026, mxltok-2026 |
| 8 | Quantification conditionnée par la grille de temps (T5 minuscule) — variante légère de 7 | 1, 3 | M | maison | wachter-2026 |
| 9 | Règle de gravure de la pédale (intervalles Transkun → Ped./*) | 2 | S | — | transkun-2024 |
| 10 | Augmentation de robustesse et affinage Transkun ; banc YouTube | 1 | M | MIT (outils) | edwards-2024 |
| 11 | Distillation du convertisseur pour CPU | 3 | M | dépend du professeur | onlinepm2s-2026 |
| 12 | Simplification à difficulté contrôlée | 2 (produit) | M | NV | simplification-2025 |
| 13 | Autres instruments (lead sheet, guitare) via spécialistes | 4 | L | variable | muscriptor-2026, yourmt3plus-2024 |

## 6. Questions ouvertes et veille

- Statut juridique des poids entraînés sur MAESTRO (Transkun, Beat This!) : la littérature n'en dit rien ; question
  juridique, pas technique.
- Personne ne publie la fusion audio + MIDI pour les premiers temps sur le classique : à surveiller (CPJKU, Klangio).
- Code d'Online PM2S (« upon publication ») ; code EngravingGNN ; licence PSE ; dépôt de la simplification Ramoneda.
- Rubato : version de conférence (doc 02 annonce « NeurIPS 2026 Spotlight », **NV** dans le PDF arXiv lu) et
  éventuelle relicence.
- Confidence-Aware Beat-Grid Correction (ICMEW 2026) et Rhythm Perceiver (ICASSP 2026) : PDF non trouvés.
- Disentangled EPR/APT (Zeng, Zhao, Wang, ICLR 2026) : même équipe que DuET, MUSTER comparable à l'état de l'art ;
  successeur probable de DuET à lire dès que le code sort.
- Beat This! Live et CASM pour la stabilité du tempo.

## 7. Erreurs ou affirmations douteuses dans nos documents

> Corrigées le 13/12/2026 dans les documents concernés (errata), sauf les lignes « NV ».


| Document | Affirmation | Constat | Statut |
|---|---|---|---|
| `docs/recherche/01-audio-vers-midi.md` l. 73 et 291 | arXiv 2607.28876 = étude de robustesse (Transkun le plus robuste) | 2607.28876 est *Learning to Predict Performance-induced Emotion Differences in Classical Piano Music* ; la vraie source de l'affirmation n'est pas retrouvée | **Erreur de référence** ; affirmation NV |
| `01-audio-vers-midi.md` l. 118 | Aria-AMT + M2ST « ressort comme le candidat » notation dans Dual Eval | La meilleure chaîne modulaire en notation est **Transkun + M2ST (OMR-NED 86,61)** ; Aria + M2ST n'est que l'exemple de la figure 1 | **Inexact** |
| `01-audio-vers-midi.md` l. 52 et 253 | Rubato : « code ou poids non confirmés », « s'il devient disponible » | Code et checkpoint publiés (github.com/nctamer/rubato-transcription, AGPL-3.0) ; doc 02 l. 90 est à jour | **Périmé** |
| `01-audio-vers-midi.md` l. 90, 204, 244 | Poids Kong « CC BY 4.0 » | Déjà marqué ⚠️ ; toujours NV (page Zenodo non revue) | NV |
| `02-midi-vers-partition.md` l. 70 | Beat This! « downbeat F1 ≈ 88 % » | 88,1 correspond à GuitarSet ; sur ASAP (piano) : 61,2 [murgul-2025] T7, 64,9 [rubato-2026] T3 | **Faux pour le piano** |
| `02-midi-vers-partition.md` l. 52 | arXiv 2604.22290 « probablement ICASSP 2026 » | Semantic Scholar / OpenAlex : ICSM 2025 ; et ses résultats utilisent des **temps de vérité terrain** | **À corriger** |
| `02-midi-vers-partition.md` l. 153 | MuseScore 47,90/49,44 MUSTER (NV) | Confirmé par [duet-2026] T2 (repris de Beyer & Dai) | Vérifié |
| `02-midi-vers-partition.md` | Rubato ≈ 64,3 sur ASAP | Confirmé : OMR-NED 64,3, ASAP n = 102 [rubato-2026] T2 | Vérifié |
| `02-midi-vers-partition.md` l. 110 / `03-…` | Code ScoreSimilarity « non trouvé / non vérifié » | `TimFelixBeyer/ScoreTransformer` (sans licence) ; déjà corrigé par `04-duet-lecture.md` | Corrigé |
| `00-synthese.md` | Transkun F1 98,3 | 98,32 sur MAESTRO v3 [transkun-2024] T2 | Vérifié |
| `03-existant-ingestion-evaluation.md` | Rubato OMR-NED 72,30 dans Dual Eval | Confirmé [dualeval-2026] | Vérifié |
| `bench/results/rapport.md` §7 l. 172-173 et `04-duet-lecture.md` l. 225 | Rubato « a lui aussi pu voir ASAP » / nos pièces | Rubato **exclut** les enregistrements de test ASAP (split test MAESTRO) et le test Beyer (§3.3, note 4) : il n'a pas vu le banc B. DuET, lui, l'a vu | **Faux** (comparaison biaisée en notre faveur) |
| `rapport-v2.md` (corrections de mètre) | Gains de chiffrage via Beat This! | `final0` est entraîné sur ASAP (README Beat This!) : gains optimistes | **À nuancer** |
| `05-multi-instrument.md` §1.2 | YourMT3+ chiffres T2 | Concordent avec notre lecture de T2 | Vérifié |
