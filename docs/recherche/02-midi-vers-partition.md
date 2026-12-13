# 02 — Du MIDI de jeu à la partition PDF, et transcription de bout en bout audio → partition

*État de l'art à décembre 2026, rédigé pour le démonstrateur piano2score (YouTube piano solo → audio → MIDI → partition → PDF).*

> **Méthode et limites de vérification.** Recherches web faites le 12/12/2026. Dans cette session, arxiv.org, zenodo.org, archives.ismir.net, huggingface.co, docs.rs et handbook.musescore.org n'étaient **pas joignables** directement. Seul GitHub l'était. Les chiffres tirés d'articles viennent donc des résumés et des extraits renvoyés par le moteur de recherche, pas des tableaux lus dans les PDF. Ils sont marqués **(NV)** = *non vérifié sur la source primaire*. Les licences de code ont été lues sur les pages GitHub, sauf mention contraire. Avant toute décision commerciale, relire les fichiers LICENSE et les tableaux des articles.

---

## 1. Résumé exécutif

1. **Le paysage a beaucoup bougé en 2025-2026.** L'approche « quantification + post-traitement par règles » (HMM de Nakamura, PM2S) est dépassée par des **transformers séquence à séquence** qui produisent directement une partition structurée (MusicXML) : MIDI2ScoreTransformer (ISMIR 2024), les modèles T5 de Klangio/KIT (2025-2026), puis **DuET** (Zeng & Wang, oct. 2026). En bout en bout audio → partition, **Rubato** (NeurIPS 2026 Spotlight, mai 2026) bat toutes les cascades mesurées.
2. **Le meilleur candidat pour le démonstrateur est DuET.** Il prend du MIDI ou de l'audio (via Transkun v2) et sort un MusicXML *déjà gravé pour la lecture* : armure, orthographe, accords, appoggiatures, plus un fichier `review.json` qui liste les endroits incertains. Le code est sous MIT, mais **les poids sont sous CC BY-NC 4.0**. Gros gain sur la pop (pertinent pour les covers YouTube) : erreur MUSTER moyenne de 6,56 % → 3,64 % sur Gangqinpu. Gain marginal sur le classique : 11,30 % → 11,22 % sur ASAP (NV).
3. **Pour la gravure et le PDF, Verovio** est le seul moteur à la fois automatisable sans interface, de bonne qualité, sous licence permissive (LGPL-3.0), embarquable en C++ et déjà disponible en Rust (crates `verovio`, `verovioxide`). **MuseScore 4 en ligne de commande** donne la plus belle mise en page, mais c'est une application Qt lourde sous GPL-3.0, adaptée au démonstrateur, pas au serverless.
4. **L'import MIDI de MuseScore n'est pas une solution.** Le panneau d'import MIDI n'existe toujours pas dans MuseScore 4 : le ticket #11918 est rouvert, sans PR, avec une activité en août 2026. Sur le benchmark ASAP, MuseScore fait une erreur MUSTER onset/offset d'environ 48/49 % contre environ 12-16 % pour les transformers (NV). C'est une **base de comparaison**, pas une brique.
5. **Le principal point dur est juridique.** Presque tous les jeux de données appariés performance ↔ partition (ASAP, ACPAS, MAESTRO) sont sous **CC BY-NC-SA 4.0**. Tous les poids entraînés dessus posent donc question pour un usage commercial. Pour un produit, il faudra soit une licence des auteurs, soit un réentraînement sur des données propres.

---

## 2. Découpage du problème

Un MIDI de jeu (« performance MIDI », sortie d'un modèle de transcription automatique, ou AMT) ne contient que des hauteurs, des instants en secondes, des durées, des vélocités et éventuellement la pédale. Pour obtenir une partition lisible, il faut estimer :

| Sous-tâche | Ce qu'on doit produire | Difficulté pour le piano solo YouTube |
|---|---|---|
| Suivi de pulsation et de premier temps (beat/downbeat) | Grille métrique, tempo variable | Rubato, introductions libres, covers « pop ballade » |
| Quantification rythmique | Onsets en temps musical, valeurs de note | Pédale qui allonge les offsets, notes « brossées », triolets et swing |
| Métrique (chiffrage, barres de mesure) | 4/4, 3/4, 6/8…, anacrouse | Récupérer les barres est la **première source d'erreur** (voir §4) |
| Tonalité et armure | Armure globale et locale | Modulations, accords d'emprunt (pop) |
| Orthographe des notes (pitch spelling) | do♯ ou ré♭ | Facile en contexte tonal (~98-99 %), plus dur en chromatique |
| Séparation des mains (portées) | Portée du haut ou du bas | Croisements, notes au milieu du clavier |
| Séparation des voix | Voix 1/2 par portée, accords | Polyphonie interne, voix qui traversent les portées |
| Gravure fine | Ligatures, hampes, liaisons de prolongation, clés, 8va, ornements | Lisibilité finale |
| Rendu | SVG, PDF, mise en page | Automatisation sans interface, licence, portabilité vers Rust |

Deux familles s'affrontent :
- **Cascade modulaire** : beat tracking → quantification → mains et voix → orthographe → gravure. Chaque étape est remplaçable et débogable, mais les erreurs se cumulent.
- **Séquence à séquence** : un transformer lit le MIDI (ou l'audio) et écrit une partition tokenisée (MusicXML, **kern, InterMo…). C'est plus cohérent globalement, mais demande des données appariées, et ces données sont rares et sous licence non commerciale.

---

## 3. MIDI de jeu → partition : état de l'art

### 3.1 Tableau comparatif des systèmes MIDI → partition

| Système | Année / lieu | Approche | Ce qu'il produit | Qualité chiffrée | Code | Poids | Licence code / poids / données d'entraînement | Maturité |
|---|---|---|---|---|---|---|---|---|
| **Nakamura et al.**, HMM à sorties fusionnées | TASLP 2017 | HMM multi-voix pour le rythme polyphonique | Rythme quantifié | +12 points de précision sur les performances polyrythmiques par rapport aux méthodes antérieures (NV) | Code C++ publié par l'auteur (licence non trouvée) | — | ? / — / — | Recherche, ancien |
| **Shibata, Nakamura & Yoshii** | Information Sciences 2021 | CRNN multi-hauteur + HMM métrique + statistiques non locales (mains séparées) | Partition (audio → partition en cascade) | Améliorations significatives grâce aux statistiques non locales (NV) ; c'était la référence « HMM » battue par Beyer 2024 | Démo : audio2score.github.io | — | ? | Recherche |
| **PM2S** (Liu, Kong, Morfi, Benetos) | ISMIR 2022 | CRNN de beat tracking + quantification, plus prédiction des mains, de l'armure et du chiffrage | MIDI de partition (puis MusicXML via music21) | Bat MuseScore 3 et Finale 27 sur toutes les sous-métriques MV2H (NV : une colonne vaut 99,8 contre Finale 82,2 et MuseScore 10,0) | github.com/cheriell/PM2S | Inclus (démo notebook) | **MIT** / poids non précisés / ASAP + ACPAS (**CC BY-NC-SA**) | Python 3.8, PyTorch 1.12, peu maintenu (89 ★) |
| **MIDI2ScoreTransformer** (Beyer & Dai) | ISMIR 2024 | Transformer encodeur-décodeur ; tokens incluant portée, hampe, ornements ; découpage aligné sur les temps | **MusicXML** | Bat PM2S et le pipeline HMM sur MUSTER ; onset/offset ≈ 15,55 / 23,84 % ; MUSTER moyen ≈ 11,30 % sur ASAP (NV, chiffres repris par des articles ultérieurs) | github.com/TimFelixBeyer/MIDI2ScoreTransformer | `MIDI2ScoreTF.ckpt` (section Releases annoncée) | **Aucun fichier LICENSE** (donc tous droits réservés par défaut) / idem / ASAP + ACPAS (NC-SA) | Forks personnalisés de music21 et score_transformer, chemin MuseScore à fixer à la main, instructions incomplètes |
| **Beat-Based Rhythm Quantization** (Wachter, Murgul, Heizmann — Klangio/KIT) | AES AIMLA 2025 (démo tardive), arXiv 2508.19262 | T5 + pré-quantification sur les temps + tokenizer dédié | Partition quantifiée | MUSTER onset 12,30 % (meilleur), offset 28,30 % (2ᵉ derrière Beyer) ; MuseScore 47,90/49,44 ; Finale 31,85/45,34 (NV) | Non trouvé (Klangio est une entreprise) | ? | ? / ? / ASAP | Recherche industrielle |
| **Transformer-Based Rhythm Quantization… Using Beat Annotations** (mêmes auteurs) | 2026, ICSM 2025 (Semantic Scholar/OpenAlex) ; résultats obtenus avec des temps de vérité terrain, arXiv 2604.22290 | Version longue du précédent, augmentations, affinage par instrument | idem | idem, MUSTER (NV) | Non trouvé | ? | ? | Recherche |
| **Murgul & Heizmann**, suivi de pulsation et de premier temps en MIDI | SMC 2025, arXiv 2507.00466 | T5, tokens MIDI → tokens de temps | Temps et premiers temps | État de l'art en MIDI symbolique ; Beat This! (audio) : downbeat F1 ≈ 61–65 sur ASAP (piano) ; le 88 % souvent cité porte sur GuitarSet | Non trouvé | ? | ? | Recherche |
| **EngravingGNN** (Karystinaios, Foscarin, Widmer) | TENOR 2025, arXiv 2509.19412 | GNN multitâche sur entrée **déjà quantifiée** : voix, portée, orthographe, armure, hampes, 8va, clés | Gravure (MusicXML/MEI) | Évalué sur J-Pop et DCML Romantic (chiffres NV) | Dépôt non retrouvé | ? | ? | Recherche |
| **Cluster and Separate** (Foscarin, Karystinaios, Nakamura, Widmer) | ISMIR 2024 | GNN : regroupement en accords + prédiction d'arêtes de voix + portée | MEI avec voix et portées | Gains « clairs et constants » sur deux jeux de données (NV) | github.com/CPJKU/piano_svsep | `pretrained_models/model.ckpt` | **MIT** / dans le dépôt / DCML (+ J-Pop privé) | Recherche, entrée MusicXML quantifiée |
| **DuET** (Wei Zeng & Ye Wang, NUS) | arXiv 2610.21467, oct. 2026 | Double encodeur : notes MIDI et trames de beat/downbeat, attention croisée bidirectionnelle ; suivi de temps et transcription conjoints | **MusicXML « lisible »** (moteur de gravure maison v1.3.2), `review.json`, MIDI de partition, temps | MUSTER moyen : Gangqinpu **6,56 → 3,64 %** ; ASAP **11,30 → 11,22 %** (NV, résumé de l'article) | github.com/wei-zeng98/DuET (CLI `duet perf.mid` ou `duet piano.wav`) | HF `Wayne42/DuET` | **MIT** / **CC BY-NC 4.0** / ASAP (NC-SA) + Gangqinpu (licence non trouvée, audio d'origine non vérifiée) | Le plus « produit » : CLI, API Python, découpage 32 s + 8 s de contexte, sans MuseScore |
| **Online PM2S** (Ye, Dannenberg, Donahue) | arXiv 2611.38049, nov. 2026 | Modèle causal distillé depuis un modèle hors ligne + raffinement périodique | Partition en temps réel | Erreur moyenne 12,65 % (en ligne) contre 11,39 % (professeur), latence 1,75 ms (NV) | Démo : lynnzye.github.io/OPM2S-demo | ? | ? | Recherche ; intéressant pour un futur mode « live » |

**Lecture.** Sur la musique classique (ASAP), la frontière plafonne autour de 11 % d'erreur MUSTER depuis 2024 : DuET ne gagne que 0,08 point sur Beyer. Les vrais progrès 2025-2026 viennent de deux directions : (a) la **musique populaire** (DuET sur Gangqinpu divise l'erreur presque par deux) ; (b) l'**exploitation explicite des temps**, avec les modèles Klangio et DuET qui suivent pulsation et transcription ensemble.

### 3.2 LLM symboliques et tokenisations
- Aucun travail trouvé où un **LLM généraliste** (texte/ABC) fasse de la quantification de MIDI de jeu à un niveau compétitif. ChatMusician signale explicitement que le MIDI de jeu tokenisé donne des rythmes instables. ABC-Eval (2025) *utilise* un convertisseur MIDI → partition spécialisé en amont plutôt qu'un LLM. MIDI-LLaMA (janv. 2026) et MuNo (2026) visent la compréhension, pas la transcription.
- Les tokenisations efficaces sont **spécialisées** : tokens de Beyer (portée, hampe, ornements), tokenizer « aligné sur les temps » de Klangio, InterMo (Rubato), **kern sérialisé par voix (Zeng 2024). **MidiTok** (MIT) est utile pour du prototypage, mais aucun système de référence ne s'appuie dessus pour cette tâche.
- Conclusion : **pas de piste LLM pour le démonstrateur** ; à surveiller pour la multimodalité ultérieure (critère 4).

### 3.3 Briques élémentaires (cascade « classique »)

| Brique | Outil | Qualité | Licence | Remarque |
|---|---|---|---|---|
| Temps et premiers temps (audio) | **Beat This!** (Foscarin, Schlüter, Widmer, ISMIR 2024), `pip install beat-this` | État de l'art sans post-traitement DBN ; downbeat F1 ≈ 61–65 sur ASAP piano (88,1 = GuitarSet) ; checkpoint `final0` entraîné sur des données incluant ASAP | **MIT, code et poids** (README) ; certaines données d'entraînement sous copyright ou CC restreint, selon le README | Fonctionne sur l'audio : peut aider DuET/PM2S lorsque le MIDI perd les accents |
| Temps (audio, ancien) | madmom | Référence avant 2024 | Code BSD, **modèles CC BY-NC-SA** (à vérifier) | Paquet vieillissant, à éviter |
| Temps (MIDI) | PM2S, Murgul 2025, DuET (intégré) | voir §3.1 | voir §3.1 | — |
| Orthographe des notes | **partitura** `estimate_spelling` (PS13s1 de Meredith) | ~98-99 % sur corpus tonal (ordre de grandeur NV) | **Apache-2.0** | Simple, fiable en tonal |
| Orthographe + armure | Bouquillard & Jacquemard (TENOR 2024), programmation dynamique « minimiser les altérations » | 99,5 % (Bach), 98,2 % (ensemble) (NV) | ? | Orienté gravure, idée à reprendre |
| Orthographe + armure | PKSpell (Foscarin et al., ISMIR 2021) | Pilotée par les données | ? | — |
| Tonalité | partitura `estimate_key` (Krumhansl-Schmuckler), music21 `analyze('key')` | Correct sur l'armure globale, faible sur les modulations | Apache-2.0 / BSD-3 | — |
| Voix | partitura `estimate_voices` (VoSA, Chew & Wu) ; **piano_svsep** (GNN, 2024) | piano_svsep > heuristiques (NV) | Apache-2.0 / MIT | piano_svsep demande une entrée quantifiée (MusicXML) |
| Mains | PM2S (tête « hand part »), Beyer (token portée), DuET, piano_svsep, EngravingGNN | Projets amateurs : ~92 % de précision (BACHprop, NV) ; mieux dans les modèles intégrés | — | Les croisements restent difficiles |
| Doigtés (option future) | Penner & Hindle 2026 (arXiv 2609.28787), statistique | Mains 90,8 %, mains + doigts 56,6 % sur PIG (NV) | ? | Leur pipeline utilise MuseScore pour MIDI → MusicXML |

---

## 4. Bout en bout : audio → partition

| Système | Année | Entrée → sortie | Qualité chiffrée | Code / poids | Licence | Commentaire |
|---|---|---|---|---|---|---|
| Román, Pertusa, Calvo-Zaragoza (et Arroyo 2022) | 2019-2022 | Audio → **kern (CTC) | Synthétique, quatuors/chorals | Code académique | ? | Fondateurs du format **kern pour A2S ; aucun travail récent d'Alfaro-Contreras trouvé spécifiquement sur l'A2S piano |
| **Piano-A2S** (Zeng, He, Wang) | IJCAI 2024 | Audio → **kern, décodeur hiérarchique (mesure puis note), pré-entraînement sur rendu expressif + affinage sur du réel | Meilleur que l'état de l'art antérieur sur MV2H en synthétique (NV) ; **OMR-NED 86,6 sur ASAP** en cascade avec Beat This! (mesuré par Rubato, NV) | github.com/wei-zeng98/piano-a2s, poids sur Google Drive | **Apache-2.0** (code) ; données MuseSyn/HumSyn/ASAP | Extraits de 5 mesures et 12 s maximum, **kern parfois invalide : « pas prêt pour le réel » selon les auteurs |
| U-MusT (Jung et al.) | arXiv 2505.12863, 2025 | Traduction unifiée image ↔ symbolique ↔ audio ; 1 300 h YouTube | OMR : SER 24,58 → 13,67 % (NV) ; pas de chiffre A2S isolé | HF `malerlab/u-must` (accès contrôlé) | **Recherche non commerciale** | Intéressant pour la multimodalité (critère 4) |
| **Rubato** (Tamer, Ebert, Yang, Smith) | arXiv 2605.24291, **NeurIPS 2026 Spotlight** | Audio → InterMo → **MusicXML** + notes jouées + temps **horodatés** | OMR-NED plus bas que **toutes** les cascades, y compris les variantes avec MIDI ou premiers temps de référence. Cascade Beat This → Piano-A2S : 88,9 (ATEPP), 86,6 (ASAP) ; avec premiers temps de référence : 77,8. Rubato ≈ 64,3 sur ASAP selon une source secondaire (NV). Une autre étude mesure 72,30, avec un protocole différent (NV) | github.com/nctamer/rubato-transcription, `rubato.ckpt` 816 Mo (FP32) | **AGPL-3.0 code et checkpoint** ; usage commercial : contacter l'auteur | Le plus fort en bout en bout ; fenêtres de 40 s avec un pas de 20 s ; AGPL incompatible avec un SaaS fermé |
| Musical-time coordinate | arXiv 2610.29928, 2026 | Audio → **kern avec une « phase de premier temps » apprise ; front-end hFT-Transformer gelé | Meilleur que Piano-A2S sur synthétique ; gain non concluant sur ASAP ; permet la transcription de pièces entières (NV) | ? | ? | Confirme que **retrouver les barres de mesure** est le verrou |
| SheetSage-A2S | ACM MM 2026, arXiv 2608.06165 | Audio pop → **kern ; 61 h, 9 468 extraits | ? | ? | ? | Données pop, mais pas spécifiquement piano solo |
| DuET (mode audio) | 2026 | Audio → Transkun v2 → DuET → MusicXML | Pas de chiffre audio publié trouvé | voir §3.1 | MIT / CC BY-NC | *En pratique, une cascade bien intégrée* |

**Constats.**
1. L'erreur dominante des cascades est la **structure métrique**. Donner les vrais premiers temps à Piano-A2S réduit l'OMR-NED de 8,8 points (NV).
2. Le bout en bout (Rubato) a dépassé les cascades en 2026 sur le classique. Pour la pop, la cascade AMT → DuET reste plus crédible, et elle est seule à offrir une licence de code permissive.
3. Les niveaux absolus restent **élevés**. Un OMR-NED de 65-90 % sur ASAP signifie qu'une partition complète demande encore des corrections humaines. D'où l'intérêt du `review.json` de DuET, qui permet une interface de relecture ciblée.

---

## 5. Métriques et jeux de données

### 5.1 Métriques

| Métrique | Ce qu'elle mesure | Implémentation | Licence | Usage recommandé |
|---|---|---|---|---|
| **MUSTER** (Nakamura et al., 2018) | Taux d'erreur : hauteur, notes manquantes, notes en trop, onset (échelle + décalage), offset/durée, moyenne. Plus bas = mieux | Outil C++ de Nakamura ; fork `amtevaluation` en Python utilisé par Beyer | Non vérifiée | **Métrique principale** de MIDI → partition depuis 2024 |
| **MV2H** (McLeod & Steedman, ISMIR 2018) | Multi-hauteur, voix, métrique, valeur, harmonie, plus une moyenne ; alignement DTW ou fichier `.match` | github.com/apmcleod/MV2H (Java canonique, port Python lent) | **MIT** | Complément « structurel » ; demande MuseScore 3 pour MusicXML → MIDI |
| **ScoreSimilarity** (Cogliati & Duan, 2017) | Erreurs de notation (orthographe, hampes, portées, armure, etc.) | Scripts associés ; DuET et Beyer l'utilisent | Non vérifiée | Mesure de la **présentation** (critère 2) |
| **OMR-NED / musicdiff** (Sheet Music Benchmark, 2025, arXiv 2506.10488) | Distance d'édition normalisée sur les symboles de notation | musicdiff (Python) | MIT (musicdiff, à vérifier) | Mesure « visuelle » de bout en bout ; utilisée par Rubato |
| **Dual Evaluation** (Wang, Yang, Tamer, Ebert, arXiv 2608.04511, 2026) | Sépare la similarité de **notation** et la fidélité de **lecture audio** ; embeddings CLaMP 3 | ? | ? | Montre que les deux axes divergent ; M2ST (MIDI2ScoreTransformer) bien classé en notation (NV) |

### 5.2 Jeux de données

| Jeu | Contenu | Licence | Note |
|---|---|---|---|
| **ASAP** (Foscarin et al. 2020) | 222-236 partitions MusicXML, ~1 067 performances MIDI (audio via MAESTRO), temps, premiers temps, chiffrages, armures | **CC BY-NC-SA 4.0** | Référence ; découpe de test « Beyer » (n = 25) souvent réutilisée |
| **(n)ASAP** (Peter et al., TISMIR 2023) | ASAP + alignements note à note (> 7 M notes, ~100 h) | Article CC BY 4.0 ; données dans le dépôt ASAP (**NC-SA**) | Utile pour l'entraînement note à note |
| **ACPAS** (Liu et al. 2021) | Audio et partitions classiques alignés (réel + synthétique) | **CC BY-NC-SA 4.0** | Utilisé par PM2S et Beyer |
| **MAESTRO** | Audio + MIDI Disklavier | **CC BY-NC-SA 4.0** | Pas de partitions |
| **Gangqinpu** (Zeng & Wang, arXiv 2610.34694, 2026) | 15 645 partitions, 18 786 performances, ~1 007 h, multigenre (pop), alignement note à note, temps ; audio sous forme d'**URL web** ; MIDI obtenu par Transkun v2 ; MusicXML pour environ la moitié | **Licence non trouvée** ; audio d'origine non vérifiée | Le plus proche de notre cas d'usage (covers pop) ; risque juridique à évaluer |
| MuseSyn / HumSyn | Partitions synthétisées (MusicXML / **kern) | MuseSyn sur demande Zenodo ; HumSyn issu de corpus Humdrum | Pré-entraînement A2S |
| PIG | Doigtés piano | Recherche | Pour une option « doigtés » |

**Conséquence.** Aucun jeu apparié performance ↔ partition de qualité n'est sous licence commerciale. Pour un produit commercial, il faudra (a) négocier les poids (DuET, Rubato), (b) entraîner sur des données propres : partitions du domaine public (IMSLP, Mutopia, OpenScore sous CC0) rendues de façon expressive, plus des enregistrements sous licence, ou (c) passer par un prestataire (par exemple Klangio, dont aucune API publique n'a été trouvée).

---

## 6. Gravure et rendu PDF

### 6.1 Comparatif des moteurs

| Outil | Rôle | Qualité de mise en page | Automatisation sans GUI | Licence | Portabilité Rust / serverless | Verdict |
|---|---|---|---|---|---|---|
| **Verovio** (RISM, C++20) | MEI natif ; import MusicXML, Humdrum/**kern, ABC, PAE → **SVG** (+ MIDI) | Très bonne (police SMuFL Leipzig/Bravura, saut de systèmes automatique) ; un peu moins fine que MuseScore/LilyPond pour la polyphonie piano dense (avis qualitatif) | Excellente : bibliothèque, `pip install verovio`, bindings JS/Python/Java/Swift/Go | **LGPL-3.0** | **La meilleure** : lib C++ statique ; crates Rust `verovio` (0.3.x, Verovio 6.2.1, sortie PDF optionnelle via une feature ; éviter la 0.3.5 qui ne compile pas sur docs.rs) et `verovioxide`(-sys) ; build cmake + compilateur C++ | **Choix principal** |
| **MuseScore Studio 4.6/4.7** (5.0 annoncé pour début 2027) | Import MusicXML/MIDI, gravure, export PDF/SVG/PNG | **La meilleure** des outils libres pour le piano (moteur de gravure retravaillé en 4.4/4.5) | CLI `mscore -o out.pdf in.musicxml`, fichiers de travaux `-j` (JSON), styles `-S` ; sans écran via `QT_QPA_PLATFORM=offscreen` ou Xvfb (à tester sur la v4) | **GPL-3.0** (appel en sous-processus = pas de contamination du code appelant ; distribution du binaire = obligations GPL) | Mauvaise : binaire Qt d'environ 200 Mo et plus, démarrage lent ; possible en conteneur (Cloud Run, Lambda image), pas en lib | **Plan B qualité / rendu « premium »** |
| **LilyPond 2.24/2.25** | Langage texte → PDF/SVG | Excellente (référence typographique) | Très bonne (CLI pure) | **GPL-3.0** | Binaire Guile, lourd ; pas de lib ; conversion MusicXML → LilyPond par `musicxml2ly` (avec pertes) | À éviter comme cible : conversion fragile ; `midi2ly` inutilisable pour du MIDI de jeu |
| **music21** (MIT/Cuthbert) | Manipulation, MusicXML/MIDI I/O, quantification simple, `makeNotation` | Pas de rendu propre (délègue à MuseScore/LilyPond) | Bonne | **BSD-3** | Python uniquement | **Colle** : manipulation et écriture MusicXML |
| **partitura** (CPJKU) | I/O MusicXML/MEI/**kern/MIDI, orthographe, tonalité, voix, alignement | Rendu via LilyPond/MuseScore | Bonne | **Apache-2.0** | Python uniquement | **Colle et analyse** (orthographe, voix, contrôles) |
| **OpenSheetMusicDisplay** (OSMD, sur VexFlow) | MusicXML → SVG dans le navigateur | Correcte, en dessous de Verovio pour le piano | PDF seulement via navigateur sans interface (Puppeteer) | **BSD-3** | TypeScript ; inutile côté Rust | **Visualiseur web** éventuel |
| VexFlow | Bas niveau JS | — | — | MIT | — | Non |
| Dorico / Sibelius / Finale | Logiciels commerciaux | Excellente | Non (GUI) ; Finale arrêté en 2024 | Propriétaire | — | Non |

### 6.2 PDF depuis Verovio
- Python : `tk.renderToSVG(page)` pour chaque page → **cairosvg** (LGPL-3.0, dépend de libcairo) ou **svglib/reportlab** → fusion avec pypdf. Le paquet `render-mcp` montre exactement cette chaîne : verovio → cairosvg → pypdf.
- Rust : `verovio` (feature `pdf`) ou SVG → **svg2pdf** + **usvg/resvg** (MIT/Apache, l'écosystème Typst). Penser à embarquer les polices SMuFL (Leipzig, sous OFL) pour un rendu identique.
- JS : la boîte à outils Verovio JS a historiquement un exemple PDF via PDFKit (non revérifié).

### 6.3 Import MIDI de MuseScore : utilisable ?
- **MuseScore 3** possédait un panneau d'import MIDI : quantification adaptative avec un pas maximal réglable, détection de n-olets, option « performance humaine », séparation des voix, découpe gauche/droite. Il est pilotable en CLI via `-M <options.xml>` (à revérifier pour la v4).
- **MuseScore 4.x** importe le MIDI avec les **réglages par défaut**, sans panneau : ticket GitHub #11918 « Restore MIDI import panel », **ouvert, sans PR**, dernière activité le 30/08/2026. Aucune amélioration de l'import MIDI dans les notes de version 4.6.
- **Qualité mesurée** : MUSTER onset/offset **47,90 / 49,44 %** sur ASAP contre 12-16 % pour les transformers (NV, arXiv 2604.22290). Liu 2022 attribue la faiblesse de MuseScore à un **tempo constant** estimé sur toute la pièce, qui provoque un décalage cumulatif. C'est inutilisable sur du rubato ; c'est tolérable seulement sur un MIDI déjà calé sur un métronome.
- **Usage recommandé** : MuseScore comme **moteur de rendu MusicXML → PDF**, et comme base de comparaison, jamais comme quantificateur.

---

## 7. Recommandation pour le démonstrateur Python

### 7.1 Chaîne principale (A)

```
YouTube → yt-dlp/ffmpeg → WAV 16 kHz mono
  → AMT piano (Transkun v2, ou le modèle retenu dans le doc 01) → performance.mid
  → DuET (MIDI → MusicXML « lisible » + review.json + temps)
  → contrôles et corrections légers (partitura/music21) : armure ↔ orthographe, mesures complètes, ambitus des portées
  → Verovio (Python) → SVG par page → cairosvg → PDF
     └ option « premium » : MuseScore 4 CLI (offscreen) → PDF
```

Pourquoi cette chaîne :
- **Critère 1 (transcription)** : DuET est l'état de l'art publié en MIDI → partition (oct. 2026), avec un **gros gain sur la pop**, qui domine les covers YouTube. Il réutilise Transkun v2, comme pour la construction de Gangqinpu, donc **sans décalage de distribution** entre l'AMT et le modèle partition. C'est un bon argument pour choisir Transkun v2 au doc 01.
- **Critère 2 (présentation)** : DuET sort directement un MusicXML gravé (armure, orthographe, accords, appoggiatures, glissandos), avec la liste des incertitudes. Verovio, ou MuseScore, se charge de la mise en page.
- **Critère 3 (vitesse)** : un seul modèle, fenêtres de 32 s ; Verovio rend en quelques centaines de ms par page (ordre de grandeur NV).
- **Intégration** : `pip install`, CLI et API Python, pas de MuseScore obligatoire.
- **Licence** : code MIT. **Les poids CC BY-NC conviennent au démonstrateur et à un usage personnel, mais bloquent un usage commercial sans accord des auteurs (NUS).**

### 7.2 Plan B (cascade modulaire, entièrement remplaçable)

```
audio → Beat This! (temps et premiers temps, MIT) ─┐
audio → AMT → performance.mid ─────────────────────┴→ MIDI2ScoreTransformer (MusicXML)
                                                     ou PM2S (MIT) + music21 → MusicXML
  → partitura : estimate_spelling (PS13) + estimate_key
  → piano_svsep (MIT) : voix et portées
  → Verovio → PDF
```
Utile si DuET pose problème (licence, robustesse) et pour **diagnostiquer** quelle étape échoue. Les premiers temps de Beat This! (audio) peuvent contraindre la mise en mesure, qui est la première source d'erreur. Attention : MIDI2ScoreTransformer n'a **pas de licence** ; PM2S est sous MIT, mais ses poids sont entraînés sur des données NC-SA.

### 7.3 Plan C / référence bout en bout
**Rubato** (audio → MusicXML horodaté) à faire tourner **en banc d'essai** contre la chaîne A sur nos propres extraits. Si l'écart est net, c'est un candidat. Mais l'**AGPL-3.0 (code et checkpoint)** impose la publication des sources du service, ou une licence commerciale. Le checkpoint de 816 Mo pèse aussi pour le serverless.

### 7.4 Base de comparaison
`MuseScore 4 CLI : performance.mid → PDF`, pour montrer le gain.

### 7.5 Évaluation à mettre en place dès le démonstrateur
- **ASAP, découpe de test Beyer** : MUSTER + MV2H, pour se comparer à la littérature.
- **20 à 30 covers pop YouTube** avec une partition de référence saisie à la main (ou achetée) : MUSTER, OMR-NED (musicdiff), plus une **grille de lisibilité humaine** (armure, chiffrage, mains, voix, altérations, liaisons, nombre de corrections nécessaires dans MuseScore).
- Temps de calcul par minute d'audio (CPU et GPU).

---

## 8. Vers une API serverless en Rust

| Étape | Option Rust | Difficulté |
|---|---|---|
| Lecture MIDI | `midly` (MIT/Apache) | Faible |
| Modèle MIDI → partition | Export ONNX de DuET (ou Beyer) → `ort` (ONNX Runtime) ou `candle` ; décodage autorégressif + cache KV à réécrire | **Élevée** : la tokenisation, la reconstruction et surtout le module de gravure DuET (« engraving 1.3.2 ») sont en Python et à **réimplémenter** |
| Écriture MusicXML/MEI | Génération directe (format texte) ; crates MusicXML peu matures | Moyenne |
| Rendu | **Crate `verovio`** (Verovio C++ lié statiquement, LGPL : liaison dynamique conseillée ou fourniture des fichiers objets) → SVG → `svg2pdf` | Faible à moyenne (build C++ dans l'image Lambda) |
| Alternative pragmatique | Garder l'inférence en Python dans un conteneur (Cloud Run/Lambda image, GPU si besoin) et ne passer en Rust que l'orchestration et le rendu | Faible |

Recommandation : **ne pas viser du Rust intégral au départ**. Une architecture hybride, avec l'inférence en conteneur Python/ONNX et l'API et le rendu Verovio en Rust, est la plus réaliste.

---

## 9. Points durs identifiés

1. **Licences des poids et des données** : NC-SA (ASAP, ACPAS, MAESTRO), CC BY-NC (poids DuET), AGPL (Rubato), absence de licence (MIDI2ScoreTransformer), Gangqinpu sans licence connue et avec un audio web d'origine non vérifiée. **Bloquant pour le commercial.**
2. **Barres de mesure et premiers temps** : première source d'erreur, aussi bien en bout en bout qu'en cascade (OMR-NED −8,8 points avec des premiers temps de référence, NV). Les introductions rubato et les anacrouses des covers pop sont des cas à risque.
3. **Plafond sur le classique** : environ 11 % d'erreur MUSTER sur ASAP depuis 2024, ce qui ne suffit pas pour une partition « juste du premier coup ». Il faut une **interface de relecture** (le `review.json` de DuET) ou export MusicXML pour MuseScore.
4. **Erreurs propagées depuis l'AMT** : notes parasites, offsets prolongés par la pédale → mauvaises valeurs de notes. Les chiffres MIDI → partition sont mesurés sur du MIDI **Disklavier propre**, pas sur une sortie AMT d'un audio YouTube compressé (écart non quantifié publiquement).
5. **Morceaux longs** : découpage en fenêtres (32 s DuET, 40 s Rubato) → incohérences possibles d'armure et de chiffrage entre fenêtres.
6. **Pop spécifique** : swing et doubles croches « laissées », accords d'emprunt (orthographe), répétitions non notées.
7. **Métriques ≠ lisibilité** : MUSTER et MV2H ne mesurent pas bien la lisibilité (ligatures, hampes, voix) ; Dual Evaluation 2026 montre la divergence notation/lecture. Prévoir une évaluation humaine.
8. **MuseScore en serverless** : binaire lourd, GPL, comportement sans écran à valider sur la v4/v5.
9. **Reproductibilité** : beaucoup de dépôts reposent sur des forks (music21, score_transformer) ou des instructions incomplètes (Beyer), et des versions anciennes de PyTorch (PM2S).

---

## 10. Sources

**MIDI → partition**
- Nakamura, Yoshii, Sagayama 2017, HMM à sorties fusionnées : https://arxiv.org/abs/1701.08343
- Shibata, Nakamura, Yoshii 2021, statistiques non locales : https://arxiv.org/abs/2008.12710 ; démo https://audio2score.github.io
- Liu et al. 2022, PM2S : https://github.com/cheriell/PM2S ; https://cheriell.github.io/research/PM2S ; https://zenodo.org/records/7316682
- Beyer & Dai 2024, MIDI2ScoreTransformer : https://arxiv.org/abs/2410.00210 ; https://github.com/TimFelixBeyer/MIDI2ScoreTransformer
- Wachter, Murgul, Heizmann 2025 : https://arxiv.org/abs/2508.19262 ; 2026 : https://arxiv.org/abs/2604.22290 ; https://publikationen.bibliothek.kit.edu/1000186966
- Murgul & Heizmann 2025, temps en MIDI : https://arxiv.org/abs/2507.00466
- DuET (Zeng & Wang 2026) : https://arxiv.org/abs/2610.21467 ; https://github.com/wei-zeng98/DuET
- Online PM2S (Ye, Dannenberg, Donahue 2026) : https://arxiv.org/abs/2611.38049 ; https://lynnzye.github.io/OPM2S-demo/
- Cluster and Separate (ISMIR 2024) : https://arxiv.org/abs/2407.21030 ; https://github.com/CPJKU/piano_svsep
- EngravingGNN (TENOR 2025) : https://arxiv.org/abs/2509.19412
- Bouquillard & Jacquemard, orthographe et armure (TENOR 2024) : https://arxiv.org/abs/2402.10247
- Penner & Hindle 2026, doigtés : https://arxiv.org/abs/2609.28787
- Beat This! : https://github.com/CPJKU/beat_this ; https://arxiv.org/abs/2407.21658
- partitura : https://github.com/CPJKU/partitura
- LLM symboliques : https://arxiv.org/abs/2402.16153 (ChatMusician) ; https://arxiv.org/abs/2509.23350 (ABC-Eval) ; https://arxiv.org/abs/2601.21740 (MIDI-LLaMA) ; https://arxiv.org/abs/2609.10351

**Audio → partition**
- Zeng, He, Wang, IJCAI 2024 : https://www.ijcai.org/proceedings/2024/862 ; https://github.com/wei-zeng98/piano-a2s
- Román et al. 2019 : https://arxiv.org/abs/1910.12086
- Rubato (NeurIPS 2026) : https://arxiv.org/abs/2605.24291 ; https://github.com/nctamer/rubato-transcription ; résumé secondaire : https://en.papernotes.org/NeurIPS2026/audio_speech/rubato_transcribing_piano_music_with_timestamps/
- Musical-time coordinate : https://arxiv.org/abs/2610.29928
- SheetSage-A2S : https://arxiv.org/abs/2608.06165
- U-MusT : https://arxiv.org/abs/2505.12863
- Transkun : https://github.com/Yujia-Yan/Transkun ; https://pypi.org/project/transkun

**Métriques et données**
- MV2H : https://github.com/apmcleod/MV2H
- Sheet Music Benchmark / OMR-NED : https://arxiv.org/abs/2506.10488
- Dual Evaluation 2026 : https://arxiv.org/abs/2608.04511
- ASAP et (n)ASAP : https://github.com/CPJKU/asap-dataset ; https://doaj.org/article/da3b385aa8cb41aa9b3ad32aa75e0ae3
- ACPAS : https://zenodo.org/record/5569680 ; https://qmro.qmul.ac.uk/xmlui/handle/123456789/79136
- Gangqinpu : https://arxiv.org/abs/2610.34694

**Gravure et rendu**
- Verovio : https://github.com/rism-digital/verovio ; https://pypi.org/project/verovio/
- Crates Rust : https://docs.rs/verovio ; https://docs.rs/crate/verovioxide ; https://lib.rs/crates/rustovio
- MuseScore CLI : https://musescore.org/en/handbook/4/command-line-usage
- Import MIDI MuseScore 4 : https://musescore.org/en/handbook/4/midi-import ; https://github.com/musescore/MuseScore/issues/11918
- MuseScore 4.6 : https://newreleases.io/project/github/musescore/MuseScore/release/v4.6.0 ; plans 5.0 : https://musescore.org/en/comment/1339327
- CairoSVG : https://cairosvg.org/documentation/
- Klangio Piano2Notes (référence commerciale) : https://klang.io/piano2notes
