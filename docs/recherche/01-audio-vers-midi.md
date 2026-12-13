# 01 — Audio → MIDI pour le piano solo : état de l'art (décembre 2026)

> Contexte : piano2score (vidéo YouTube → audio → MIDI → partition → PDF).
> Critères par ordre de priorité : 1) qualité de transcription, 2) qualité de la partition produite, 3) vitesse, 4) extension à d'autres instruments.
> Date de rédaction : 12/12/2026.

---

## 0. En bref

- **Premier choix pour le démonstrateur : Transkun V2** (Yan & Duan, ISMIR 2024), `pip install transkun`. C'est le meilleur score publié et utilisable sur MAESTRO v3 (onset F1 98,3 %, onset+offset 93,5 %, avec vélocité 93,0 %). Il gère la pédale, a les meilleurs résultats rapportés en robustesse (bruit et réverbération), et son code est sous MIT. Il tourne sur CPU, environ 0,7× le temps réel sur 2 vCPU. Il a déjà servi à transcrire 1 000 h d'audio piano issu du web (jeu Gangqinpu, 2026).
- **Plan B : Kong et al. (ByteDance), `piano_transcription_inference`.** Environ 1,5 point de moins en onset et 10 points de moins en onset+offset. En contrepartie, c'est le plus portable : **plusieurs exports ONNX communautaires existent déjà**, avec au moins un worker Rust. Les poids sont annoncés sous CC BY 4.0 (à vérifier). Il gère aussi la pédale.
- **Candidat à évaluer en parallèle : Aria-AMT (EleutherAI).** Modèle seq2seq de type Whisper, pré-entraîné sur du synthétique, conçu pour la robustesse aux timbres et à la qualité d'enregistrement. Il exige un GPU en pratique, et ni la licence des poids ni ses chiffres ne sont vérifiés.
- **À surveiller : Rubato (2026), un modèle audio → partition de bout en bout.** Il saute l'étape MIDI et obtient une meilleure similarité de notation que les cascades (audio→MIDI→partition). Aucun code ni poids public n'a été confirmé. Cela pourrait changer l'architecture du produit en V2.
- **Point juridique bloquant pour un usage commercial :** presque tous les poids de piano sont entraînés sur **MAESTRO (CC BY-NC-SA 4.0)**. Certains poids sont explicitement non commerciaux (hFT : CC BY-NC-SA ; MuScriptor : CC BY-NC). Voir §6.

---

## 1. Méthodologie et limites de cette note

- Recherches web menées le 12/12/2026 : ISMIR 2024/2025/2026, ICASSP 2025/2026, arXiv 2025-2026, GitHub, PyPI.
- **Limite importante :** dans cet environnement, seuls github.com et pypi.org étaient lisibles directement. arxiv.org, zenodo.org, huggingface.co et archives.ismir.net étaient bloqués par le proxy. Les chiffres tirés des papiers ont donc été recoupés à partir d'extraits de moteur de recherche, des README GitHub et de citations dans d'autres papiers. Chaque chiffre porte une marque :
  - ✅ lu directement (README GitHub ou PyPI) ou concordant dans au moins deux sources ;
  - ⚠️ une seule source secondaire, ou chiffre de mémoire non revérifié ;
  - ❓ inconnu.
- Avant toute décision définitive, il faut relire les tableaux des papiers originaux, en particulier Transkun V2, Aria-AMT, Rubato et Dual Evaluation.

### Rappel des métriques (mir_eval, standard du domaine)
- **Note onset F1** : la hauteur est correcte et l'attaque tombe à ±50 ms. C'est la métrique la plus pertinente pour une partition.
- **Onset+offset F1** : en plus, la fin de note est à ±20 % de la durée (ou ±50 ms). Elle dépend fortement de la convention adoptée : pédale « étendue » (offset au relâchement de la pédale) ou offset au relâchement de la touche.
- **Onset+offset+vélocité F1** : en plus, la vélocité est correcte à une tolérance normalisée près.
- **MAESTRO v3** : environ 200 h de Disklavier, enregistrements propres de concours. **MAPS** : piano Disklavier et synthèse, autre acoustique ; c'est le test « hors distribution » classique. **SMD** : Saarland Music Data.

---

## 2. Tableau comparatif

Les F1 portent sur MAESTRO v3 test sauf mention contraire. Le temps « 3 min » est un ordre de grandeur pour un morceau de 3 minutes.

| Modèle (année) | Onset F1 | On+Off F1 | On+Off+Vél F1 | MAPS (onset) | Pédale | 3 min CPU | 3 min GPU | Installation | ONNX / Rust | Licence code | Licence poids | Données d'entraînement | Activité |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Transkun V2** (Yan & Duan, ISMIR 2024) | **98,32** ✅ | **93,49** ✅ (pédale étendue) / 81,5 sans ext. ✅ | **92,96** ✅ | 88,5 ; **92,2** (V2 Aug) ✅ | Oui (sustain, 95,4 activation ; 86,4 onset) ✅ | ~2–2,5 min (2 vCPU) ⚠️ | ~3 s (RTX 4090, ~59× TR) ⚠️ | `pip install transkun`, poids inclus (wheel de 51 Mo), PyTorch quelconque | Pas d'export officiel ; un port Rust/ONNX communautaire (« Transkun-Rust », ort) a été signalé mais renvoyait 404 ⚠️ | MIT ✅ | Non précisée (poids dans le paquet pip MIT) ❓ | MAESTRO v3 (CC BY-NC-SA) | v2.0.1 (09/2024), peu de commits depuis |
| **Kong et al.** high-res (ByteDance, TASLP 2021) | 96,72 ✅ | 82,47 ⚠️ | 80,92 ⚠️ | ~88,4 avec réentraînement augmenté (Edwards 2024) ⚠️ | Oui (pedal onset F1 91,86) ✅ | ~2 min (2 vCPU) ⚠️ | quelques s ⚠️ | `pip install piano_transcription_inference`, checkpoint de 172 Mo sur Zenodo, développé sous PyTorch 1.4 (fonctionne avec les versions récentes) | **Oui** : plusieurs exports ONNX sur HF (Ossia avec worker Rust, song2midi-onnx en fp16, piano-studio-models, mobimml, version web) ✅ | MIT (inférence) / Apache-2.0 (entraînement) ✅ | CC BY 4.0 selon un dépôt dérivé ⚠️ | MAESTRO v2 | Dépôt d'entraînement **archivé le 08/12/2025** ; inférence v0.0.6 (01/2025) |
| **hFT-Transformer** (Sony, ISMIR 2023) | 97,44 ✅ | 90,53 ✅ | 89,48 ✅ | 85,07 ⚠️ | Non ❓ | ❓ | ❓ | Pas de paquet pip, Python 3.6, scripts d'évaluation seulement (pas de CLI wav→mid documentée) | Non | MIT ✅ | **CC BY-NC-SA 4.0** (explicite) ✅ | MAESTRO v3 | 6 commits, figé |
| **Onsets & Frames** (Google, 2018/2019) | ~95,3 ⚠️ (94,80 selon Kong) | ~80,5 ⚠️ | 77,54 ✅ | ~84 avec augmentation ⚠️ | Non (pédale seulement via l'extension des offsets) | ❓ (TF1, lourd) | ❓ | Magenta (TF1, environnement obsolète) | Ports PyTorch tiers | Apache-2.0 | Apache-2.0 (Magenta) ⚠️ | MAESTRO | Magenta en maintenance minimale |
| **MT3** (Google, ICLR 2022) | ~96 ⚠️ | ~83 ⚠️ | 82,18 (Magenta « Transformer » piano) ⚠️ | ❓ | Non | lent (T5, JAX) | ~dizaines de s ⚠️ | JAX/T5X, Colab ; pénible en local | Non | Apache-2.0 | ❓ | MAESTRO, Slakh, MusicNet, GuitarSet, URMP… | Figé (2022) |
| **YourMT3+** (Chang et al., MLSP 2024) | 96,52 / 96,98 sans post-traitement ⚠️ | inférieur à Transkun_Aug (sur le trio MAESTRO v2) ⚠️ | ❓ | ❓ | Non | lent ❓ | Démo HF Space sur GPU | `pip yourmt3` (non officiel ?, 08/2025), transformers==4.45.1 | Non | **GPL-3.0** ✅ | ❓ | Multi-jeux (MAESTRO, Slakh…) | Actif 2024-2025 |
| **Basic Pitch** (Spotify, ICASSP 2022) | ~70,9 ⚠️ | ~10,5 ⚠️ | — (pas de vélocité fiable) | ❓ | Non | **~3 s** ✅ (~1 s/min) | — | `pip install basic-pitch[onnx]`, TF < 2.15.1 | **ONNX, TFLite, CoreML officiels** ; NeuralNote (C++) | Apache-2.0 ✅ | Apache-2.0 ✅ | Multi-instruments (MAESTRO inclus ?) ❓ | v0.4.0 (08/2024) |
| **Aria-AMT** (EleutherAI, 2024-2025) | ~97–98,9 ⚠️ (« note accuracy » 98,86 dans le tableau 7 d'Aria-MIDI) | ~84 ⚠️ | ❓ | 91,78 ⚠️ (meilleure généralisation que Kong selon les auteurs) | Oui (tokens pédale) ⚠️ | lent (seq2seq de type Whisper-medium) ❓ | ~10–30 s estimés ❓ ; options `-compile` et `-q8` (int8 seulement sur GPU BF16) | `git clone` + `pip install -e .`, **Python 3.11** | Non | Apache-2.0 ✅ | **Non précisée** ❓ (poids sur GCS ou HF) | Synthétique (MIDI rendu) puis fine-tuning MAESTRO | 61 commits ; utilisé pour Aria-MIDI (ICLR 2025, environ 1,2 M de fichiers) |
| **MuScriptor** (Kyutai + Mirelo, 07/2026) | ❓ (non publié sur MAESTRO) | ❓ | ❓ | ❓ | ❓ | `small` utilisable sur CPU | `large` (1,4 Md de params) demande un GPU | `pip install muscriptor`, Python 3.10–3.12 ; sortie MusicXML/PDF via MuseScore 4 | ❓ | MIT ✅ | **CC BY-NC 4.0** ✅ | 11 000 h réelles + synthétique | Très actif (2026) |
| **Harmonica** (BandLab, arXiv 09/2026) | ❓ | ❓ | ❓ | moins bon que HPPNet sur MAPS ⚠️ | ❓ | « nano » : ~1 600× TR ; 7× TR sur CPU d'iPhone (ONNX) ⚠️ | — | Pas de code officiel (implémentation non officielle + `harmonica-amt`) | ONNX (selon le papier) | — | — | Multi-sources | Soumis à ICASSP 2027 |
| **Rubato** (Tamer et al., arXiv 05/2026) — audio → **partition** | 97,0 « note F1 » ⚠️ (contre 98,3 « Tkun ») | — | — | — | ❓ | ❓ | ❓ | code et poids publiés (nctamer/rubato-transcription, AGPL-3.0) | — | ❓ | ❓ | ❓ | Récent |
| **PianoPoet** (arXiv 12/2026) | 97,94 ⚠️ (meilleur autorégressif ; 98,36 pour le meilleur discriminatif) | ❓ | ❓ | ❓ | ❓ | ❓ | ❓ | ❓ | — | ❓ | ❓ | MAESTRO + 590 h synthétiques d'Aria-MIDI | Papier de quelques jours |

**Lecture rapide.** Sur MAESTRO, le plafond est atteint : tout ce qui est récent se situe entre 97 et 98,4 en onset F1. **Les écarts qui comptent sont ailleurs :**
- (a) l'onset+offset, qui fait jouer les durées de note dans la partition : Transkun 93 contre Kong 82 ;
- (b) la robustesse hors distribution ;
- (c) l'exploitabilité réelle (pip, licence, portabilité).

---

## 3. Analyse par modèle

### 3.1 Transkun V2 (Yujia Yan & Zhiyao Duan, Univ. Rochester) — ★ recommandé
- **Principe.** V1 (NeurIPS 2021) est un *neural semi-CRF* qui score directement des intervalles (note ou pédale) plutôt que des trames. V2 (ISMIR 2024, « Scoring Time Intervals using Non-Hierarchical Transformer for Automatic Piano Transcription ») remplace le backbone par un Transformer encoder-only non hiérarchique, de type ViT. Le décodage est non autorégressif, donc sans hallucinations en boucle comme les seq2seq.
- **Scores (README, MAESTRO v3).**
  - V2 : 98,32 / 93,49 / 92,96, pédale onset 86,4.
  - V2 Aug : 98,40 / 93,14 / 92,64.
  - SMD (V2 Aug) : 98,8 en onset.
  - MAPS (V2 Aug) : 92,2 en onset, contre 88,5 sans augmentation. C'est la preuve directe que l'augmentation aide hors distribution.
- **Point fin pour la partition.** Le checkpoint installé par défaut via pip est « **V2 No Pedal Ext** » : il est fine-tuné depuis V2 Aug et produit des offsets au **relâchement de la touche**, pas à la fin de la pédale. Pour une partition, c'est la bonne convention : une note pédalée reste écrite avec sa durée « au doigt ». La pédale est sortie séparément (CC64). Son onset+offset de 81,5 vient seulement de ce changement de convention et ne signale pas une régression.
- **Robustesse.**
  - *Erratum* : une version antérieure attribuait à arXiv 2607.28876 une étude de robustesse (Transkun le plus robuste sous bruit et réverbération). Ce papier traite en réalité d'émotions en interprétation ; la source de l'affirmation n'est pas retrouvée (non vérifié). Notre banc C1 mesure directement la robustesse de Transkun : −0,04 F1 attaques en grande salle, −0,06 au smartphone fort.
  - Gangqinpu (arXiv 2610.34694, 2026) a choisi Transkun V2 pour transcrire **1 007 h d'audio piano issu du web** (pop, jazz, classique). C'est un cas d'usage très proche du nôtre.
  - Dans « Phase-Based Onset Enhancement » (2026), sur le trio MAESTRO v2, Transkun_Aug dépasse nettement YourMT3+ en onset+offset+vélocité.
- **Vitesse.**
  - CPU : environ 40 s pour 60 s d'audio sur 2 vCPU Xeon (test communautaire informel ⚠️), soit 2 à 2,5 min pour 3 min. Sur un CPU desktop 8 cœurs, compter probablement de 30 s à 1 min (estimation).
  - GPU : environ 59× le temps réel sur RTX 4090 (mesure du papier Harmonica ⚠️), soit environ 3 s pour 3 min.
- **Installation.** `pip install transkun` puis `transkun in.mp3 out.mid [--device cuda]`. Dépendances : torch, torchaudio, ncls, pretty-midi, pydub (ffmpeg), mir-eval. Les poids sont inclus dans le paquet : rien à télécharger à part.
- **Portabilité Rust.** Pas d'export officiel. Le cœur du modèle (Transformer et convolutions) s'exporte en ONNX sans difficulté particulière attendue. En revanche, **le décodage semi-CRF (Viterbi sur intervalles) doit être réécrit en Rust**. C'est un algorithme simple (programmation dynamique), quelques centaines de lignes. Un port communautaire « Transkun-Rust » (ONNX + crate `ort`, poids 2.0.1) a été repéré via une recherche, mais l'URL renvoyait 404 au moment de la vérification ⚠️.
- **Licence.** Code MIT. Aucune licence séparée n'est donnée pour les poids, qui sont distribués dans le paquet pip MIT. Ils sont entraînés sur MAESTRO (CC BY-NC-SA) : voir §6.
- **Activité.** Dernière release 2.0.1 le 28/09/2024 ; dépôt stable, peu actif. L'auteur annonce un réentraînement « from scratch » de la variante No Ext.

### 3.2 Kong et al. — « High-resolution Piano Transcription with Pedals » (ByteDance) — ★ plan B
- **Principe.** CRNN qui régresse les temps précis d'onset et d'offset, ce qui donne une résolution sous la trame. Il inclut un modèle de pédale séparé. Il a longtemps été la référence de facto ; il a servi à créer GiantMIDI-Piano, ATEPP et PiJAMA.
- **Scores (MAESTRO v2).** Onset 96,72 ✅ ; onset+offset 82,47 et +vélocité 80,92 ⚠️ ; pédale onset 91,86 ✅.
- **Robustesse.** Elle est connue pour être moyenne hors distribution. Edwards et al. (IEEE SPL 2024) montrent un sur-apprentissage marqué de l'acoustique MAESTRO. Leur **réentraînement augmenté** (égaliseur, bruit, transposition, réverbération, plus MAESTRO « re-performed ») atteint 88,4 F1 en onset sur MAPS sans données MAPS. **Ce checkpoint robuste est publié sur Zenodo (record 10610212)** et constitue la variante de Kong à préférer. Kim & Lerch (2024) montrent aussi une chute nette de Kong quand le SNR baisse.
- **Vitesse.** CPU environ 37–40 s par minute sur 2 vCPU ⚠️. Un export ONNX mesuré par Ossia est environ 2× plus lent que PyTorch sur CPU.
- **Portabilité.** C'est le meilleur atout de Kong. Plusieurs exports ONNX publics existent : ossia-music/piano-transcription-onnx, dont le worker Rust produit un MIDI identique octet par octet ; szz185/song2midi-onnx, avec log-mel intégré et version fp16 ; bulpara/piano-to-score-onnx ; LanOss/mobimml (onnxruntime-web, pédale incluse). Attention : l'entrée est souvent fixée à des fenêtres de 10 s à 16 kHz.
- **Licences.** Code d'inférence MIT ; dépôt d'entraînement Apache-2.0 (**archivé le 08/12/2025**). Les poids Zenodo sont annoncés sous CC BY 4.0 par un dépôt dérivé ⚠️ (à confirmer sur la page Zenodo). Entraînement sur MAESTRO v2.

### 3.3 hFT-Transformer (Sony, ISMIR 2023)
- Transformer hiérarchique fréquence-temps à 2 niveaux, 5,5 M de paramètres. MAESTRO v3 : 97,44 / 90,53 / 89,48 ✅ ; MAPS : 85,07 en onset ⚠️. Il a été dépassé par Transkun V2 sur toutes les métriques.
- Il ne gère pas la pédale. Le dépôt ne fournit que des scripts d'évaluation (pas de CLI wav→midi documentée), avec un environnement en Python 3.6.
- **Les poids sont explicitement sous CC BY-NC-SA 4.0** (fichier LICENSE-CHECKPOINTS). Ce choix de Sony est la position la plus prudente juridiquement sur l'héritage de licence de MAESTRO.
- **À écarter** pour le démonstrateur.

### 3.4 Onsets & Frames (Google Magenta)
- C'est la référence historique : CNN+LSTM avec une tête onset qui conditionne la tête frame. Sur MAESTRO, environ 95 en onset et 77,54 en onset+offset+vélocité ✅.
- Il tourne sous TensorFlow 1 / Magenta, environnement obsolète. Il n'a d'intérêt que comme baseline : **à écarter**.

### 3.5 MT3 (Google, ICLR 2022) et YourMT3+ (QMUL, MLSP 2024)
- **MT3** : seq2seq T5 multi-instruments. Sur le piano, il est correct (onset ~96, onset+offset+vélocité ~82) mais en dessous des spécialistes. L'environnement JAX/T5X est pénible. Il peut halluciner ou boucler, comme tout modèle autorégressif.
- **YourMT3+** : encodeur PerceiverTF hiérarchique, variante mixture of experts, augmentation par stems croisés. Il est meilleur que MT3, et le vainqueur de l'AMT Challenge 2025 l'a utilisé comme base avec un encodeur fondation MusicFM. Sur MAESTRO : 96,5–97,0 en onset ⚠️, mais nettement moins bon que Transkun en offset et vélocité.
- Le **code est sous GPL-3.0**, ce qui est contraignant pour un produit fermé.
- **Pertinent seulement pour l'axe « multi-instruments »** (critère 4), et MuScriptor le dépasse désormais (§3.8).

### 3.6 Basic Pitch (Spotify, ICASSP 2022)
- Modèle très léger, environ 17 k paramètres, agnostique à l'instrument, avec pitch bend. **Extrêmement rapide** (~1 s par minute d'audio sur CPU).
- Le meilleur atout côté portabilité : ONNX, TFLite et CoreML officiels, et un plugin C++ NeuralNote. **Licence Apache-2.0 pour le code et les poids.**
- Sur le piano en revanche, il est **nettement insuffisant**. Un test communautaire informel ⚠️ donne 70,9 en onset et 10,5 en onset+offset sur MAESTRO. Il ne fournit pas de vélocité fiable ni de pédale.
- Utilisable seulement comme mode « aperçu instantané » ou pour d'autres instruments.

### 3.7 Aria-AMT (EleutherAI — Bradshaw, Colton, Spangher, Biderman)
- Encodeur-décodeur de type Whisper (« medium-double »). Il est **pré-entraîné sur un grand corpus de MIDI synthétisés en audio** (plusieurs timbres et conditions), puis fine-tuné sur MAESTRO. Les auteurs mettent en avant la **robustesse aux timbres et à la qualité d'enregistrement**. Ils proposent une métrique de type DTW pour l'évaluation hors distribution.
- Il a servi à transcrire **Aria-MIDI** (ICLR 2025) : environ 1,19 M de fichiers et environ 100 000 h de piano, **audio collecté sur YouTube**. C'est exactement notre distribution cible.
- **Scores.** Le tableau 7 d'Aria-MIDI donnerait 98,86 sur MAESTRO et 91,78 sur MAPS en « note accuracy » ⚠️ (métrique exacte non confirmée). Le rapport technique donne environ 0,97 en onset ⚠️.
- **Dual Evaluation** (arXiv 2608.04511, 2026) teste 8 modèles audio→MIDI combinés à 3 convertisseurs MIDI→partition : MT3, ISMIR21, ISMIR22 small et base, Basic Pitch, ByteDance/Kong, Transkun, Aria-AMT. La meilleure chaîne modulaire en notation y est **Transkun + MIDI2ScoreTransformer (OMR-NED 86,61)** ; Aria-AMT + M2ST n'est que l'exemple de la figure 1 (erratum, cf. `docs/litterature/fiches/dualeval-2026.md`). Le même papier montre que **c'est surtout le convertisseur MIDI→partition qui détermine le compromis lisibilité / fidélité**.
- **Inconvénients.** Python 3.11 obligatoire, installation depuis git. **Licence des poids non précisée.** Le pré-entraînement synthétique est « propre », mais le fine-tuning utilise MAESTRO. Le modèle est autorégressif, donc risque d'hallucinations ou d'omissions sur des passages hors distribution. Il est lent sur CPU. Aucun export ONNX.
- **À benchmarker** contre Transkun sur nos propres extraits YouTube.

### 3.8 Modèles 2025-2026 notables
- **MuScriptor** (Kyutai + Mirelo, juillet 2026, arXiv 2607.08168). Transformer decoder-only, 103 M / 307 M / 1,4 Md de paramètres, multi-instruments. Entraîné sur 11 000 h réelles annotées plus du synthétique.
  - Sur son jeu de test multi-instruments : onset F1 de 60,4 contre 32,5 pour YourMT3+.
  - Il sort directement **MusicXML et PDF** via MuseScore 4.
  - **Poids CC BY-NC 4.0**, donc non commerciaux. Aucun chiffre piano sur MAESTRO n'est publié.
  - C'est **la meilleure option actuelle pour le critère 4 (multi-instruments)** en usage personnel ou de recherche.
- **Rubato** (Tamer, Ebert, Yang, Smith, arXiv 2605.24291, mai 2026). Encodeur-décodeur conditionné par prompt (environ 180 M de params, FastConformer, info secondaire ⚠️) qui produit **directement une partition piano à deux portées avec timestamps** (notation textuelle « InterMo »).
  - Il dépasse les cascades audio→MIDI→partition en précision de notation, **même quand les cascades reçoivent le MIDI vérité terrain**.
  - En note F1 MAESTRO, 97,0 contre 98,3 pour Transkun ⚠️.
  - **C'est la direction de recherche la plus importante pour notre produit**, puisque notre critère n°2 est la qualité de partition. Disponibilité du code et des poids non confirmée.
- **PianoPoet** (arXiv 2612.11981, décembre 2026). Modèle autorégressif qui unifie transcription et rendu. Onset F1 de 97,94 contre 98,36 pour le meilleur discriminatif ⚠️. C'est la confirmation que les modèles discriminatifs (Transkun) restent légèrement en tête sur la transcription pure.
- **Harmonica** (BandLab, arXiv 2609.04640). Famille de modèles légers à convolution harmonique, utilisés en production par BandLab. La version « nano » (26 k params) tourne à environ 1 600× le temps réel, et environ 7× TR sur un CPU d'iPhone via ONNX. Il est agnostique à l'instrument et moins bon que les spécialistes piano sur MAPS. Pas de code officiel. Il montre qu'une **piste « Basic Pitch moderne »** est possible pour la vitesse.
- **Autres travaux 2025-2026** :
  - D3RM (raffinement par diffusion discrète, ICASSP 2025, KAIST) ;
  - Transformer à attention éparse (Wei & Yoshii, 2509.09318 : même F1, coût réduit) ;
  - Streaming piano transcription with sustain pedal (Wei et al., 2503.01362 : streaming comparable à l'offline) ;
  - Minimum-latency real-time AMT (Hu et al., ISMIR 2025 : moins de 30 ms, robuste « in-the-wild ») ;
  - Optimal transport piano transcription (ICASSP 2026) ;
  - High-res sustain pedal depth across room acoustics (ISMIR 2025) ;
  - Cross-version consistency (ISMIR 2025 : évaluation sans annotation, **utile pour mesurer la robustesse sur nos données YouTube sans vérité terrain**).

  Aucun de ces travaux ne fournit à ce jour un paquet prêt à l'emploi supérieur à Transkun V2.
- **Modèles fondation audio** (MERT, MuQ, MusicFM).
  - Pour l'AMT, leur usage reste au stade de la recherche. Le vainqueur de l'AMT Challenge 2025 (multi-instruments) a combiné YourMT3+ et un encodeur MusicFM. SheetSage-A2S (2026) utilise MuQ pour l'audio→partition.
  - Aucune preuve qu'ils battent Transkun sur le piano solo. Leur intérêt potentiel est la **robustesse** et le **multi-instruments**, au prix d'une forte hausse du coût d'inférence.

---

## 4. Robustesse à l'audio YouTube

### 4.1 Les risques réels
- **Acoustique.** C'est le facteur dominant d'après la littérature. Les modèles entraînés sur MAESTRO (un seul Disklavier Yamaha, salle de concours, prise propre) **sur-apprennent l'acoustique** (Edwards et al. 2024). La **réverbération** est le point le plus faible : PianoVAM (ISMIR 2025) constate que l'augmentation par bruit récupère bien le bruit mais mal la réverbération d'église.
- **Prise smartphone.** Elle cumule filtrage, compression de dynamique (AGC) et bruit.
- **Compression YouTube (AAC/Opus ~128–160 kb/s).** Aucune étude contrôlée trouvée. L'effet est probablement mineur à ces débits par rapport à la réverbération ou au micro ⚠️ (hypothèse à tester). PianoPoet note toutefois qu'un codec neuronal à **très** bas débit dégrade l'onset F1.
- **Piano désaccordé, ou accordé autrement qu'à 440 Hz.** Aucune étude dédiée trouvée. L'augmentation par **transposition fine (pitch shift)** est la mieux documentée : +3,1 F1 hors distribution sur MAPS selon Edwards et al. Elle couvre en partie ce cas.
- **Pianos numériques ou VST** (fréquents sur YouTube, tutoriels « Synthesia »). Le timbre est souvent proche de l'échantillonnage, donc plutôt favorable. Le pré-entraînement synthétique d'Aria-AMT les couvre bien.

### 4.2 Techniques pour rendre robuste (si on réentraîne ou fine-tune)
1. **Chaîne d'augmentation** (Edwards et al. 2024 ; Mobile-AMT, EUSIPCO 2024 ; Hu et al. ISMIR 2025) :
   - réverbération par convolution avec des réponses impulsionnelles réelles ;
   - égaliseur aléatoire et simulation de micro de téléphone ;
   - bruit ambiant à SNR de 0 à 30 dB, **en gardant une part de données propres**, car Kim & Lerch 2024 montrent qu'un entraînement 100 % bruité dégrade le propre ;
   - pitch shift de ±50 cents ;
   - compression de dynamique ;
   - ré-encodage codec (AAC/Opus/MP3 à débit aléatoire). Ce dernier point n'est pas dans la littérature mais il est trivial à ajouter.
2. **Données « re-performed » ou multi-pianos.** MAESTRO rejoué sur d'autres pianos (Edwards) ; rendu de MIDI avec plusieurs soundfonts ou modèles physiques (Pianoteq), dans l'esprit du pré-entraînement synthétique d'Aria-AMT.
3. **Pseudo-labels sur YouTube.** Transcrire de grands corpus avec un modèle « professeur », filtrer par confiance ou par **cohérence entre versions** (ISMIR 2025), puis fine-tuner. Aria-MIDI et Gangqinpu fournissent déjà des paires audio web / MIDI transcrit, mais sous licence NC.
4. **Fine-tuning léger de Transkun V2 Aug** avec cette chaîne, plutôt qu'un réentraînement complet. Le code d'entraînement est disponible dans le dépôt.

### 4.3 Prétraitement utile (sans réentraîner)
- **Normalisation.** Mono, rééchantillonnage au taux attendu par le modèle (16 kHz pour Kong ; 44,1 kHz pour Transkun, à vérifier), normalisation du niveau à environ −1 dBFS en pic ou à un LUFS cible. Ce n'est utile que si le niveau est très faible : les modèles sont normalisés en interne, mais les vélocités en dépendent.
- **Rognage des silences, intros parlées et outros** : détection d'activité musicale, ou découpe manuelle dans l'interface.
- **Séparation de sources (Demucs).**
  - Elle est **inutile, voire nuisible, pour du piano solo propre** : elle introduit des artefacts.
  - Utile seulement si la vidéo contient voix, public ou accompagnement. Le stem « piano » de `htdemucs_6s` est réputé **faible** (rapport communautaire ⚠️). Il vaut mieux soustraire voix et batterie (`htdemucs`, sortie « other ») que d'extraire le stem piano.
  - Recommandation : **ne pas l'activer par défaut** ; la proposer en option pour les vidéos « piano + chant ».
- **Débruitage classique** (soustraction spectrale, RNNoise) : déconseillé par défaut, car il abîme les transitoires d'attaque. À n'utiliser que pour un souffle très fort.
- **Détection de l'accord global.** Estimer l'écart à 440 Hz (par exemple `librosa.estimate_tuning`) puis rééchantillonner pour recentrer si l'écart dépasse ±20 cents. Cela traite le cas d'un piano accordé à 432/435 Hz. Faible coût, gain probable ⚠️ (non mesuré dans la littérature).
- **Récupérer la meilleure piste audio** avec yt-dlp (`bestaudio`, souvent Opus ~160 kb/s), sans ré-encodage MP3 intermédiaire.

---

## 5. Vitesse : ordres de grandeur pour 3 min d'audio

| Modèle | CPU (laptop/serveur 2–8 cœurs) | GPU (classe RTX 3090/4090) | Commentaire |
|---|---|---|---|
| Basic Pitch | ~2–5 s | — | ONNX/TFLite |
| Kong (PyTorch) | ~1,5–2 min (2 vCPU) ⚠️ ; ~30–60 s sur 8 cœurs (estimé) | ~3–5 s (estimé) | ONNX environ 2× plus lent que PyTorch sur CPU (Ossia) |
| Transkun V2 | ~2–2,5 min (2 vCPU) ⚠️ ; ~40–80 s sur 8 cœurs (estimé) | ~3 s (59× TR, 4090) ⚠️ | non autorégressif, donc prévisible |
| Aria-AMT | plusieurs minutes (estimé ❓) | ~10–30 s (estimé ❓), accéléré par `-compile -q8` | autorégressif |
| YourMT3+ / MT3 | très lent | ~dizaines de s | autorégressif |
| MuScriptor | `small` correct sur CPU ; `large` lent | `large` recommandé | autorégressif |

Pour une API serverless (Lambda, Cloud Run CPU), Transkun ou Kong en ONNX sur CPU, pour 3 min d'audio, représente environ 1 à 2 min de calcul. C'est acceptable en mode asynchrone (file de tâches) mais pas en synchrone. Un GPU serverless (Modal, RunPod…) ramène le traitement sous 10 s.

---

## 6. Licences : synthèse et risque juridique

| Brique | Code | Poids | Données d'entraînement | Usage commercial ? |
|---|---|---|---|---|
| Transkun V2 | MIT | Non spécifiée (inclus dans le paquet pip MIT) | MAESTRO v3 (CC BY-NC-SA 4.0) | **Zone grise** : code OK ; poids dérivés de données NC |
| Kong / piano_transcription_inference | MIT / Apache-2.0 | CC BY 4.0 annoncé ⚠️ | MAESTRO v2 (CC BY-NC-SA 4.0) | **Zone grise** (même problème) |
| Kong réentraîné robuste (Edwards 2024, Zenodo 10610212) | (Apache-2.0) | ❓ | MAESTRO + re-performed | Zone grise |
| hFT-Transformer | MIT | **CC BY-NC-SA 4.0** | MAESTRO v3 | **Non** |
| Onsets & Frames / MT3 | Apache-2.0 | Apache-2.0 ⚠️ / ❓ | MAESTRO (+ Slakh, MusicNet…) | Zone grise |
| YourMT3+ | **GPL-3.0** | ❓ | multi (dont MAESTRO) | Copyleft (contamine si distribué) |
| Basic Pitch | Apache-2.0 | Apache-2.0 | multi-instruments (MAESTRO inclus ? ❓) | **Oui**, le plus sûr, mais qualité insuffisante |
| Aria-AMT | Apache-2.0 | **Non spécifiée** ❓ | synthétique + MAESTRO | Zone grise / à clarifier avec EleutherAI |
| MuScriptor | MIT | **CC BY-NC 4.0** | 11 000 h réelles + synthétique | **Non** |
| Jeux dérivés : Aria-MIDI, GiantMIDI, Gangqinpu | — | — | Aria-MIDI CC BY-NC-SA 4.0 ; autres à vérifier | Non (pour entraîner un modèle commercial) |

**Analyse.**
- La question de savoir si des poids entraînés sur des données CC BY-NC-SA « héritent » de la clause NC **n'est pas tranchée juridiquement**. Sony (hFT) a choisi par prudence de l'appliquer ; Transkun, Kong et Google ne l'ont pas fait.
- **Usage personnel ou démonstrateur : aucun problème** avec Transkun, Kong ou Aria-AMT.
- **Usage commercial : avis juridique requis.** La voie « propre » serait de **réentraîner Transkun** (code MIT) sur des données sans clause NC :
  - MIDI du domaine public ou sous licence permissive, rendus avec des pianos virtuels sous licence commerciale ;
  - plus des enregistrements maison sur Disklavier ou piano numérique avec capture MIDI.

  MAPS est aussi sous licence NC ⚠️. Ce chantier est conséquent (plusieurs centaines d'heures d'audio, environ 1 semaine sur GPU), mais faisable.

---

## 7. Recommandation pour le démonstrateur Python

### 1er choix : **Transkun V2** (checkpoint pip par défaut « No Pedal Ext » ; tester aussi « V2 Aug »)
**Pourquoi :**
1. Meilleure qualité publiée, à la fois en onset (98,3–98,4) et surtout en **onset+offset (93) et vélocité (93)**, ce qui donne des durées et des nuances exploitables dans la partition.
2. Meilleure robustesse rapportée (bruit, réverbération, MAPS 92,2 avec augmentation) et déjà utilisé à grande échelle sur de l'audio web (Gangqinpu).
3. Il produit **notes + pédale CC64**, avec des offsets au relâchement de la touche, la bonne convention pour la notation.
4. Il s'installe en une ligne, poids inclus, et tourne sur CPU.
5. Le décodage non autorégressif est déterministe : ni hallucinations ni boucles.
6. Code MIT, architecture exportable en ONNX ; seul le semi-CRF est à réimplémenter en Rust.

**Pipeline conseillé :**
`yt-dlp bestaudio → ffmpeg (mono, rééchantillonnage, normalisation) → [option : estimation de l'accord et recentrage] → [option : Demucs si voix ou accompagnement] → transkun --device cuda|cpu → MIDI (notes + CC64)`.

### Plan B : **Kong et al. — `piano_transcription_inference`**, de préférence avec le **checkpoint réentraîné et augmenté d'Edwards et al. 2024** (Zenodo 10610212)
**Pourquoi :**
- environ 1,5 point de moins en onset, mais toujours de très bonne qualité ;
- pédale gérée ;
- **chemin ONNX/Rust déjà défriché** par plusieurs exports publics, dont un avec un worker Rust ;
- poids annoncés sous CC BY 4.0.

C'est le plan B naturel si la portabilité Rust devient prioritaire, ou si Transkun pose problème. Point faible : un onset+offset plus faible (~82) et un dépôt d'entraînement archivé.

### À évaluer en parallèle (une semaine de travail)
- **Aria-AMT**, sur GPU, à cause de son orientation « robustesse YouTube » et de son bon comportement dans Dual Evaluation couplé à MIDI2ScoreTransformer.
- **Banc d'essai interne.** 15 à 20 extraits YouTube de 30 à 60 s, variés : concert, smartphone, salon réverbérant, piano droit désaccordé, piano numérique, tutoriel Synthesia. Mesurer l'onset F1 sur quelques extraits annotés à la main (ou alignés sur une partition connue), la **cohérence entre versions** sur plusieurs interprétations d'une même pièce, et surtout **la lisibilité de la partition finale** après l'étape MIDI→partition. Dual Evaluation montre que le classement change selon le convertisseur.

### Veille / V2
- **Rubato (2026)** : audio → partition de bout en bout. Code et poids publiés (AGPL-3.0) ; il pourrait remplacer les étapes 2 et 3 du pipeline.
- **MuScriptor** pour le multi-instruments (critère 4), en usage non commercial uniquement.
- **Harmonica** pour un mode ultra-rapide ou embarqué.

---

## 8. Sources

### Modèles et dépôts
- Transkun (code, model cards V2 / V2 Aug / No Ext) : https://github.com/Yujia-Yan/Transkun
- Transkun sur PyPI (v2.0.1, 28/09/2024) : https://pypi.org/project/transkun
- Yan & Duan, « Scoring Time Intervals using Non-Hierarchical Transformer for Automatic Piano Transcription », ISMIR 2024 : https://arxiv.org/abs/2404.09466
- Kong et al., « High-resolution Piano Transcription with Pedals by Regressing Onset and Offset Times » : https://arxiv.org/abs/2010.01815
- bytedance/piano_transcription (archivé le 08/12/2025) : https://github.com/bytedance/piano_transcription
- piano_transcription_inference : https://github.com/qiuqiangkong/piano_transcription_inference — https://pypi.org/project/piano-transcription-inference
- Checkpoint Kong (Zenodo) : https://zenodo.org/records/4034264
- Exports ONNX de Kong : https://huggingface.co/ossia-music/piano-transcription-onnx — https://huggingface.co/szz185/song2midi-onnx — https://github.com/andrew-silvestri/piano-studio-models — https://huggingface.co/bulpara/piano-to-score-onnx — https://huggingface.co/LanOss/mobimml-piano-transcription
- Port Rust de Transkun (signalé, 404 lors de la vérification) : https://github.com/XibeoFlower/Transkun-Rust
- hFT-Transformer : https://github.com/sony/hFT-Transformer — https://arxiv.org/abs/2307.04305
- Onsets & Frames : https://arxiv.org/abs/1710.11153 — MAESTRO : https://arxiv.org/abs/1810.12247
- MT3 : https://arxiv.org/abs/2111.03017 — https://magenta.tensorflow.org/transcription-with-transformers
- YourMT3+ : https://github.com/mimbres/YourMT3 — https://arxiv.org/abs/2407.04822
- Basic Pitch : https://github.com/spotify/basic-pitch — https://arxiv.org/abs/2203.09893 — https://pypi.org/project/basic-pitch
- Aria-AMT : https://github.com/EleutherAI/aria-amt — rapport technique : https://www.alexander-spangher.com/papers/aria_amt.pdf
- Aria-MIDI (ICLR 2025) : https://arxiv.org/abs/2504.15071 — https://proceedings.iclr.cc/paper_files/paper/2025/file/f7f5f501282771c96bb3fedcc96bedfe-Paper-Conference.pdf — jeu de données : https://huggingface.co/datasets/loubb/aria-midi
- MuScriptor : https://github.com/muscriptor/muscriptor — https://arxiv.org/abs/2607.08168 — https://kyutai.org/blog/2026-07-10-muscriptor/ — https://huggingface.co/MuScriptor/muscriptor-large
- Harmonica : https://arxiv.org/abs/2609.04640 — https://github.com/z-huang/harmonica
- Rubato : https://arxiv.org/abs/2605.24291
- PianoPoet : https://arxiv.org/abs/2612.11981
- D3RM : https://arxiv.org/abs/2501.05068
- Transformer à attention éparse (Wei & Yoshii 2025) : https://arxiv.org/abs/2509.09318
- Streaming piano transcription with sustain pedal (2025) : https://arxiv.org/abs/2503.01362

### Évaluation, robustesse, jeux de données
- A Dual Evaluation for Music Transcription (2026) : https://arxiv.org/abs/2608.04511
- Gangqinpu (2026, transcrit avec Transkun V2) : https://arxiv.org/abs/2610.34694 — https://github.com/wei-zeng98/gangqinpu
- Edwards et al., « A Data-Driven Analysis of Robust Automatic Piano Transcription » (IEEE SPL 2024) : https://arxiv.org/abs/2402.01424 — checkpoint : https://zenodo.org/records/10610212
- Kim & Lerch, « Towards Robust Transcription: Exploring Noise Injection Strategies » (2024) : https://arxiv.org/abs/2410.14122
- Mobile-AMT (EUSIPCO 2024) : https://eurasip.org/Proceedings/Eusipco/Eusipco2024/pdfs/0000036.pdf
- Hu et al., Minimum Latency Real-Time Piano Transcription (ISMIR 2025) : https://arxiv.org/abs/2509.07586 — https://ismir2025program.ismir.net/poster_339.html
- PianoVAM (ISMIR 2025) : https://arxiv.org/abs/2509.08800
- Cross-version consistency (ISMIR 2025) : https://ismir2025program.ismir.net/poster_122.html
- Programme ISMIR 2025 : https://ismir.net/conferences/ismir-2025/
- Phase-Based Onset Enhancement (2026, Transkun contre YourMT3+) : https://arxiv.org/abs/2610.29222
- AMT Challenge 2025 (MusicFM + YourMT3+) : https://arxiv.org/abs/2603.27528
- ICASSP 2026, papiers acceptés : https://cmsworkshops.com/ICASSP2026/papers/accepted_papers.php
- Benchmark CPU communautaire (Transkun / ByteDance / Basic Pitch, informel) : https://github.com/kiyoshithekidd/college-of-keys/issues/144
- Towards Musically Informed Evaluation of Piano Transcription Models : https://arxiv.org/abs/2406.08454
