# Index de la littérature — piano2score

Mis à jour le 13/12/2026. Pertinence : **3** = touche directement un défaut ou une étape de notre chaîne ;
**2** = idée ou ressource utile ; **1** = veille. « Lu » : **oui** = fiche détaillée dans `fiches/` (lecture
intégrale ou partielle indiquée dans la fiche) ; **non** = résumé ou citation seulement. **NV** = non vérifié.
Liens arXiv sous la forme `arXiv:XXXX.XXXXX` → https://arxiv.org/abs/XXXX.XXXXX.

## A. MIDI d'interprétation → partition (quantification, mètre, voix, orthographe)

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| duet-2026 | 2026 | DuET: Note–Frame Dual Encoding for Piano Performance-to-Score Transcription | Zeng, Wang | arXiv (prépubl.) | MIDI→partition | 3 | oui | code MIT ; poids CC BY-NC 4.0 | arXiv:2610.21467 |
| m2st-2024 | 2024 | End-to-end Piano Performance-MIDI to Score Conversion with Transformers | Beyer, Dai | ISMIR 2024 | MIDI→partition, ornements | 3 | oui | code + ckpt, **sans licence** | arXiv:2410.00210 |
| pm2s-2022 | 2022 | Performance MIDI-to-Score Conversion by Neural Beat Tracking | Liu, Kong, Morfi, Benetos | ISMIR 2022 | MIDI→partition | 2 | oui | code + poids MIT | zenodo.org/records/7316682 |
| wachter-2026 | 2026 | Transformer-Based Rhythm Quantization of Performance MIDI Using Beat Annotations | Wachter, Murgul, Heizmann | ICSM 2025 (selon S2/OpenAlex) | quantification conditionnée par les temps | 3 | oui | aucun | arXiv:2604.22290 |
| wachter-2025 | 2025 | Beat-Based Rhythm Quantization of MIDI Performances | Wachter, Murgul, Heizmann | AES AIMLA 2025 (LBD) | idem | 2 | non (dans wachter-2026) | aucun | arXiv:2508.19262 |
| murgul-2025 | 2025 | Beat and Downbeat Tracking in Performance MIDI Using an End-to-End Transformer | Murgul, Heizmann | SMC 2025 | temps sur MIDI | 2 | oui | annotations seules (sans licence) | arXiv:2507.00466 |
| onlinepm2s-2026 | 2026 | Real-Time Hybrid Performance-MIDI-to-Score Transcription with Offline-to-Online KD | Ye, Dannenberg, Donahue | arXiv | MIDI→partition temps réel, distillation | 3 | oui | code annoncé | arXiv:2611.38049 |
| engravinggnn-2025 | 2025 | EngravingGNN: A Hybrid GNN for End-to-End Piano Score Engraving | Karystinaios, Foscarin, Widmer | TENOR/SMC 2025 | gravure multi-tâches | 3 | oui | pas de code | arXiv:2509.19412 |
| clusterseparate-2024 | 2024 | Cluster and Separate: a GNN Approach to Voice and Staff Prediction | Foscarin, Karystinaios, Nakamura, Widmer | ISMIR 2024 | voix, portées | 3 | oui | code + modèles MIT | arXiv:2407.21030 |
| pse-2026 | 2026 | Pitch Spelling Jazz Lead Sheets, Solo Transcriptions, Classical Piano and Monophonic Scores | Bouquillard, Jacquemard | arXiv | orthographe, armure | 3 | oui | GitLab Inria (licence NV) | arXiv:2606.20198 |
| pse-2024 | 2024 | Engraving Oriented Joint Estimation of Pitch Spelling and Local and Global Keys | Bouquillard, Jacquemard | ISMIR 2024 (NV) | orthographe, armure | 2 | non (dans pse-2026) | idem | arXiv:2402.10247 |
| pkspell-2021 | 2021 | PKSpell: Data-Driven Pitch Spelling and Key Signature Estimation | Foscarin, Audebert, Fournier-S'niehotta | ISMIR 2021 | orthographe | 2 | non | code (NV) | arXiv:2107.14009 |
| shibata-2021 | 2021 | Non-Local Musical Statistics as Guides for Audio-to-Score Piano Transcription | Shibata, Nakamura, Yoshii | Information Sciences | HMM, mètre | 1 | non | NV | arXiv:2008.12710 |
| nakamura-2017 | 2017 | Rhythm Transcription of Polyphonic Piano Music Based on Merged-Output HMM | Nakamura, Yoshii, Sagayama | IEEE/ACM TASLP | quantification HMM | 1 | non | outil C++ (NV) | arXiv:1701.08343 |
| confbeatgrid-2026 | 2026 | Confidence-Aware Beat-Grid Correction for Symbolic MIDI | NV | ICMEW 2026 | grille de temps symbolique | 2 | non (pas de PDF) | NV | doi:10.1109/icmew69720.2026.11720824 |
| frankenamt-2026 | 2026 | FrankenAMT: a deformed transformer-classifier for symbolic beat tracking | Jezidžić, Mihelčić | arXiv | temps sur MIDI | 1 | non | NV | arXiv:2612.04163 |

## B. Audio → partition de bout en bout

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| rubato-2026 | 2026 | Rubato: Transcribing Piano Music with Timestamps | Tamer, Ebert, Yang, Smith | arXiv | A2S multi-tâches | 3 | oui | code + ckpt AGPL-3.0 (github.com/nctamer/rubato-transcription) | arXiv:2605.24291 |
| musicaltime-2026 | 2026 | A Learned Musical-Time Coordinate for Piano Audio-to-Score Transcription | Wang, Huang | arXiv | A2S, phase de mesure | 2 | oui | code MIT + ckpt | arXiv:2610.29928 |
| pianoa2s-2024 | 2024 | End-to-End Real-World Polyphonic Piano Audio-to-Score Transcription with Hierarchical Decoding | Zeng, He, Wang | IJCAI 2024 (NV) | A2S, EPR synthétique | 2 | oui | code Apache-2.0 | arXiv:2405.13527 |
| tutti-2026 | 2026 | TUTTI: Toward Generalizable Audio-to-Score Transcription via Fully Synthesized Data | Hu, Wang, Wu et al. | ISMIR 2026 | A2S synthétique | 2 | oui | code MIT ; corpus CC BY-NC 4.0 | arXiv:2609.00640 |
| sheetsagea2s-2026 | 2026 | Audio-to-Score Transcription using Pre-trained Features, Data Augmentation, and SheetSage-A2S | Cummins, Huang, D'Hooge et al. | arXiv | A2S (lead sheet) | 1 | non | NV | arXiv:2608.06165 |
| sheetsage2-2026 | 2026 | SheetSage2: Coherent Lead-Sheet Transcription with Synthetic Supervision | Jiang, Yuan et al. | arXiv | A2S lead sheet | 1 | non | modèle publié (NV) | arXiv:2610.05336 |
| rhythmperceiver-2026 | 2026 | Audio-to-Score Jazz Solo Transcription with the Rhythm Perceiver | NV | ICASSP 2026 | A2S jazz, rythme | 1 | non | NV | doi:10.1109/icassp55912.2026.11461977 |
| whispera2s-2024 | 2024 | Whisper-based audio-to-score (NV titre exact) | NV | arXiv | analogie Whisper | 1 | non | NV | arXiv:2410.17209 |
| umust-2025 | 2025 | Unified Cross-modal Translation of Score Images, Symbolic Music, and Performance Audio | NV | arXiv | traduction multimodale | 2 | non | NV | arXiv:2505.12863 |
| roman-2019 | 2019 | A Holistic Approach to Polyphonic Music Transcription with Neural Networks | Román, Pertusa, Calvo-Zaragoza | ISMIR 2019 | A2S **kern | 1 | non | NV | arXiv:1910.12086 |

## C. Transcription audio → MIDI (piano et multi-instrument)

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| transkun-2024 | 2024 | Scoring Time Intervals Using Non-Hierarchical Transformer for Automatic Piano Transcription | Yan, Duan | ISMIR 2024 | AMT piano | 3 | oui | code MIT ; poids (données MAESTRO NC) | arXiv:2404.09466 |
| kong-2021 | 2021 | High-resolution Piano Transcription with Pedals by Regressing Onset and Offset Times | Kong, Li, Song, Chen, Wang | IEEE/ACM TASLP | AMT piano, pédale | 1 | non | code MIT (NV) | arXiv:2010.01815 |
| hft-2023 | 2023 | Automatic Piano Transcription with Hierarchical Frequency-Time Transformer | Toyama et al. | ISMIR 2023 | AMT piano | 1 | non | NV | arXiv:2307.04305 |
| oaf-2018 | 2018 | Onsets and Frames: Dual-Objective Piano Transcription | Hawthorne et al. | ISMIR 2018 | AMT piano | 1 | non | Apache-2.0 | arXiv:1710.11153 |
| edwards-2024 | 2024 | A Data-Driven Analysis of Robust Automatic Piano Transcription | Edwards, Dixon, Benetos, Maezawa, Kusaka | IEEE SPL 2024 (NV) | robustesse | 3 | oui | données Zenodo (NV) | arXiv:2402.01424 |
| pianopoet-2026 | 2026 | PianoPoet: Unifying Piano Transcription and Rendering via Autoregressive Modeling | Bradshaw, Zhong et al. (Sony) | arXiv | AMT + rendu | 2 | oui | aucun | arXiv:2612.11981 |
| harmonica-2026 | 2026 | Harmonica: Accurate and Lightweight Instrument-Agnostic Music Transcription | Ou, Martel, Hennessy-Priest, Cho | arXiv | AMT légère | 2 | oui | aucun | arXiv:2609.04640 |
| streamingpedal-2025 | 2025 | Streaming Piano Transcription ... with Sustain Pedal Detection | Wei, Zhao, Wu, Yoshii | ISMIR 2025 (NV) | AMT en flux, pédale | 1 | oui | aucun | arXiv:2503.01362 |
| minlatency-2025 | 2025 | Exploring System Adaptations for Minimum Latency Real-Time Piano Transcription | Hu, Peter, Schlüter, Widmer | arXiv | AMT temps réel | 1 | non | NV | arXiv:2509.07586 |
| kwon-2024 | 2024 | Towards Efficient and Real-Time Piano Transcription Using Neural Autoregressive Models | Kwon, Jeong, Nam | arXiv | AMT temps réel | 1 | non | NV | arXiv:2404.06818 |
| ov-2023 | 2023 | Onsets and Velocities: Affordable Real-Time Piano Transcription | Fernandez | arXiv | AMT légère | 1 | non | NV | arXiv:2303.04485 |
| basicpitch-2022 | 2022 | A Lightweight Instrument-Agnostic Model for Polyphonic Note Transcription | Bittner et al. (Spotify) | ICASSP 2022 | AMT légère | 1 | non | Apache-2.0 (NV) | arXiv:2203.09893 |
| d3rm-2025 | 2025 | D3RM: discrete denoising diffusion refinement for piano transcription | NV | ICASSP 2025 (NV) | AMT | 1 | non | NV | arXiv:2501.05068 |
| sparseattn-2025 | 2025 | Sparse attention piano transcription (titre NV) | NV | arXiv | AMT efficace | 1 | non | NV | arXiv:2509.09318 |
| hierlm-2025 | 2025 | Hierarchical language-model-based transcription (titre NV) | NV | arXiv | AMT | 1 | non | NV | arXiv:2501.03038 |
| ottrans-2026 | 2026 | Optimal-transport transcription (titre NV) | NV | arXiv | AMT | 1 | non | NV | arXiv:2605.17405 |
| snapping-2026 | 2026 | Snapping Matters: Context-Aware Onset Refinement for AMT | Saha, Berendes, Müller | arXiv | alignement d'attaques, données | 1 | non | NV | arXiv:2606.11903 |
| pedaldepth-2025 | 2025 | High-Resolution Sustain Pedal Depth Estimation from Piano Audio Across Room Acoustics | Fang, Zhang, Wang, Fujinaga | ISMIR 2025 (NV) | pédale | 2 | non | code github kunfang98927/PedalDetection (NV) | arXiv:2507.04230 |
| scorevelocity-2025 | 2025 | Score-Informed Transformer for Refining MIDI Velocity in AMT | He, Togneri, Huang | arXiv | vélocité | 1 | non | code (NV) | arXiv:2508.07757 |
| musinfeval-2024 | 2024 | Towards Musically Informed Evaluation of Piano Transcription Models | Hu, Marták, Cancino-Chacón, Widmer | ISMIR 2024 | évaluation AMT | 2 | non | NV | arXiv:2406.08454 |
| kimlerch-2024 | 2024 | Robustness of piano transcription to noise (titre NV) | Kim, Lerch | arXiv | robustesse | 1 | non | NV | arXiv:2410.14122 |
| crossversion-2025 | 2025 | Cross-version consistency of piano transcription (titre NV) | Venohr, Ding, Weiss | ISMIR 2025 | robustesse | 2 | non | NV | doi:10.5281/zenodo.17706388 |
| phaseonset-2026 | 2026 | Phase-Based Onset Enhancement for Piano Transcription in Ensemble Settings | NV | arXiv | robustesse | 1 | non | NV | arXiv:2610.29222 |

## D. Axe « modèle fondation » (multi-instrument, échelle, auto-supervisé, symbolique)

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| mt3-2022 | 2022 | MT3: Multi-Task Multitrack Music Transcription | Gardner, Simon, Manilow, Hawthorne, Engel | ICLR 2022 | multi-instrument | 2 | oui | code + poids Apache-2.0 | arXiv:2111.03017 |
| yourmt3plus-2024 | 2024 | YourMT3+: Multi-Instrument Music Transcription with Enhanced Transformer Architectures | Chang, Benetos, Kirchhoff, Dixon | IEEE MLSP 2024 | multi-instrument | 2 | oui | code GPL-3.0 | arXiv:2407.04822 |
| muscriptor-2026 | 2026 | MuScriptor: An Open Model for Multi-Instrument Music Transcription | Rouard, Krause, Roebel, Simon-Gabriel, Défossez | ISMIR 2026 | échelle, synthétique, MERT | 3 | oui | code MIT ; poids CC BY-NC 4.0 | arXiv:2607.08168 |
| ariamidi-2025 | 2025 | Aria-MIDI: A Dataset of Piano MIDI Files for Symbolic Music Modeling | Bradshaw, Colton | ICLR 2025 | pseudo-étiquetage massif | 2 | oui | données CC BY-NC-SA ; outils Apache-2.0 | arXiv:2504.15071 |
| ariassl-2025 | 2025 | Aria: generative and contrastive pretraining on symbolic piano (titre NV) | Bradshaw et al. | arXiv | modèle symbolique pré-entraîné | 2 | non (résumé) | Apache-2.0 | arXiv:2506.23869 |
| nosupervision-2026 | 2026 | Music Transcription with (Almost) No Supervision | Shin, Wan, Liu et al., Thickstun | arXiv | non apparié, cycle | 2 | oui | NV | arXiv:2605.24193 |
| sonido-2025 | 2025 | Music Foundation Model as Generic Booster for Music Downstream Tasks | Liao, Takida, Ikemiya et al. (Sony) | TMLR 2025 | caractéristiques fondation pour AMT | 2 | oui | non publié | arXiv:2411.01135 |
| randomized-2026 | 2026 | Randomized Scores and Diverse Timbres: Augmenting AMT with Online-Generated Data | Xia, Zhang, Kong | arXiv | synthétique : timbre > structure | 2 | non (résumé) | NV | arXiv:2610.11197 |
| violintl-2025 | 2025 | Is Transfer Learning Necessary for Violin Transcription? | Peng, Wang, Su, Cheung | arXiv | transfert piano→violon | 1 | non (résumé) | NV | arXiv:2508.13516 |
| musicfm-2023 | 2023 | A Foundation Model for Music Informatics (MusicFM) | Won, Hung, Le | ICASSP 2024 | encodeur auto-supervisé | 1 | non | NV | arXiv:2311.03318 |
| mert-2023 | 2023 | MERT: Acoustic Music Understanding Model with Large-Scale Self-supervised Training | Li, Yuan et al. | ICLR 2024 | encodeur auto-supervisé | 1 | non | Apache-2.0 / CC BY-NC (NV) | arXiv:2306.00107 |
| muq-2025 | 2025 | MuQ: Self-Supervised Music Representation Learning with Mel RVQ | Zhu et al. | arXiv | encodeur auto-supervisé | 1 | non | NV | arXiv:2501.01108 |
| whisper-2022 | 2022 | Robust Speech Recognition via Large-Scale Weak Supervision (Whisper) | Radford et al. | ICML 2023 | analogie robustesse par l'échelle | 1 | non | MIT | arXiv:2212.04356 |
| mxltok-2026 | 2026 | Does Notation Matter? MusicXML Tokenisation for Symbolic Music Generation and Understanding | Poltronieri, Spanio, Chieppa, Serra, Rocamora | arXiv | tokenisation, pré-entraînement partitions | 2 | oui | code (licence NV) ; PDMX | arXiv:2610.34247 |
| notagen-2025 | 2025 | NotaGen: Advancing Musicality in Symbolic Music Generation with LLM Training Paradigms | Wang, Wu et al. | IJCAI 2025 (NV) | LLM de partitions (ABC) | 1 | non | NV | arXiv:2502.18008 |

## E. Suivi de temps, mètre, alignement

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| beatthis-2024 | 2024 | Beat This! Accurate Beat Tracking Without DBN Postprocessing | Foscarin, Schlüter, Widmer | ISMIR 2024 | temps audio | 3 | oui | code MIT ; ckpt (ASAP dans l'entraînement) | arXiv:2407.21658 |
| beatthislive-2026 | 2026 | Beat This! Live – Online Beat and Downbeat Tracking by Predicting the Future | Juhász, Schlüter, Widmer | ISMIR 2026 | temps en ligne | 1 | non (dans beatthis-2024) | code MIT | arXiv:2611.34277 |
| explorethis-2026 | 2026 | Explore This! Beat and Downbeat Tracking from a Learned Tatum Grid | Kihlborg, Holzapfel | arXiv | mètre structuré | 2 | oui | code MIT | arXiv:2610.14817 |
| casm-2026 | 2026 | CASM: Context-Aware Semi-Markov Post-Processor for Beat Tracking | He, Meng, Ju | arXiv | décodage temps, tempo double/moitié | 2 | non | NV | arXiv:2610.09318 |
| skipthatbeat-2025 | 2025 | Skip That Beat: Augmenting Meter Tracking Models for Underrepresented Time Signatures | Morais, McFee | ISMIR 2025 (NV) | mètres rares (3/4, 6/8) | 2 | non | code (NV) | arXiv:2502.12972 |
| lcbeating-2026 | 2026 | LC-Beating (titre NV) | NV | arXiv | temps | 1 | non | NV | arXiv:2612.07074 |
| tempoest-2025 | 2025 | Tempo estimation (titre NV) | NV | arXiv | tempo | 1 | non | NV | arXiv:2504.18502 |
| a2salign-2026 | 2026 | Precise and Simple Audio-to-Score Alignment | Peter, Hu, Widmer | arXiv | alignement | 2 | non | NV | arXiv:2605.20014 |
| gluenote-2024 | 2024 | TheGlueNote: Learned Representations for Robust and Flexible Note Alignment | Peter, Widmer | ISMIR 2024 | alignement note à note | 1 | non | NV | arXiv:2408.04309 |
| matchmaker-2025 | 2025 | Matchmaker: real-time score following library (titre NV) | NV | arXiv | suivi de partition | 1 | non | NV | arXiv:2510.10087 |
| rumaa-2025 | 2025 | RUMAA (titre NV) | NV | arXiv | alignement avec reprises | 1 | non | NV | arXiv:2507.12175 |
| repeats-2024 | 2024 | Alignment with repeats/jumps (titre NV) | NV | arXiv | alignement, reprises | 1 | non | NV | arXiv:2411.07428 |
| alignbench-2026 | 2026 | Assessing Alignment in AMT Datasets: A Benchmark for Scoring Methods | de Souza Brandão et al. | arXiv | qualité d'alignement des données | 1 | non | NV | arXiv:2611.14443 |
| parangonar | 2023 | parangonar (outil d'alignement note à note) | Peter et al. | logiciel | alignement | 2 | non | github.com/sildater/parangonar (licence NV) | — |

## F. Métriques et évaluation

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| dualeval-2026 | 2026 | A Dual Evaluation for Music Transcription | Wang, Yang, Tamer, Ebert, Smith | TISMIR (soumis) | notation vs écoute, humains | 3 | oui | code MIT ; tables CC BY 4.0 | arXiv:2608.04511 |
| smb-2025 | 2025 | Sheet Music Benchmark: Standardized OMR Evaluation | Martinez-Sevilla et al. | arXiv | OMR-NED | 2 | oui | musicdiff MIT ; SMB sur HF | arXiv:2506.10488 |
| mv2h-2018 | 2018 | Evaluating Automatic Polyphonic Music Transcription (MV2H) | McLeod, Steedman | ISMIR 2018 | MV2H | 2 | non | github.com/apmcleod/MV2H | — |
| muster-2018 | 2018 | Towards Complete Polyphonic Music Transcription: Integrating Multi-Pitch Detection and Rhythm Quantization (MUSTER) | Nakamura, Benetos, Yoshii, Dixon | ICASSP 2018 | MUSTER | 2 | non | wrapper TimFelixBeyer/amtevaluation.github.io | — |
| scoresim-2017 | 2017 | A Metric for Music Notation Transcription Accuracy (ScoreSimilarity) | Cogliati, Duan | ISMIR 2017 | ScoreSimilarity | 2 | non | github.com/TimFelixBeyer/ScoreTransformer (sans licence) | — |

## G. Données

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| gangqinpu-2026 | 2026 | Gangqinpu: A Multi-Genre, Multi-Task Piano Dataset | Zeng, Mathur, Wang | arXiv | audio/MIDI/partition alignés | 2 | oui | code MIT ; données CC BY-NC-SA 4.0 | arXiv:2610.34694 |
| pianocore-2026 | 2026 | PianoCoRe: Combined and Refined Piano MIDI Dataset | Borovik | TISMIR 2026 | MIDI aligné | 2 | oui | CC BY-NC-SA 4.0 | arXiv:2605.06627 |
| symupe-2025 | 2025 | SyMuPe / PERiScoPe | Borovik et al. | ACM MM 2025 | interprétations alignées | 2 | non | CC BY-NC-SA 4.0 | arXiv:2511.03425 |
| pdmx-2024 | 2024 | PDMX: A Large-Scale Public Domain MusicXML Dataset | Long, Novack, Berg-Kirkpatrick, McAuley | ICASSP 2025 (NV) | partitions libres | 3 | non (survol) | CC-0 / domaine public déclaré | arXiv:2409.10831 |
| spdmx-2026 | 2026 | SPDMX (titre NV) | NV | arXiv | dérivé de PDMX | 1 | non | NV | arXiv:2611.09140 |
| giantmidi-2020 | 2020 | GiantMIDI-Piano: A Large-Scale MIDI Dataset for Classical Piano Music | Kong et al. | TISMIR | MIDI transcrit | 1 | non | README : CC BY 4.0 | arXiv:2010.07061 |
| maestro-2019 | 2019 | Enabling Factorized Piano Music Modeling and Generation with MAESTRO | Hawthorne et al. | ICLR 2019 | audio/MIDI piano | 2 | non | CC BY-NC-SA 4.0 | arXiv:1810.12247 |
| asap-2020 | 2020 | ASAP: a Dataset of Aligned Scores and Performances | Foscarin et al. | ISMIR 2020 | partitions alignées | 2 | non | CC BY-NC-SA 4.0 | github.com/CPJKU/asap-dataset |
| nasap-2023 | 2023 | (n)ASAP: note-aligned ASAP | Peter et al. | TISMIR 2023 | alignement note à note | 2 | non | CC BY-NC-SA 4.0 | — |
| atepp-2022 | 2022 | ATEPP: A Dataset of Automatically Transcribed Expressive Piano Performance | Zhang et al. | ISMIR 2022 | banc réel sans fuite | 2 | non | CC BY 4.0 (NV) | github.com/tangjjbetsy/ATEPP |
| piast-2024 | 2024 | PIAST: piano dataset with audio, symbolic and text (titre NV) | NV | arXiv | texte | 1 | non | NV | arXiv:2411.02551 |
| pianovam-2025 | 2025 | PianoVAM (titre NV) | NV | arXiv | vidéo/audio/MIDI | 1 | non | NV | arXiv:2509.08800 |
| skypiano-2026 | 2026 | SKY-Piano (titre NV) | NV | arXiv | données piano | 1 | non | NV | arXiv:2607.27296 |

## H. Tokenisations, modèles symboliques, OMR

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| miditok-2023 | 2023 | MidiTok: A Python Package for MIDI File Tokenization | Fradet et al. | ISMIR 2021 LBD / arXiv | tokenisation | 1 | non | MIT (vérifié) | arXiv:2310.17202 |
| bpe-2023 | 2023 | Byte Pair Encoding for Symbolic Music | Fradet et al. | EMNLP 2023 | tokenisation | 1 | non | — | arXiv:2301.11975 |
| lmx-2024 | 2024 | Practical End-to-End Optical Music Recognition for Pianoform Music (LMX) | Mayer, Straka, Hajič, Pecina | ICDAR 2024 | encodage LMX | 2 | non (survol) | github.com/ufal/olimpic-icdar24 (NV) | arXiv:2403.13763 |
| legato-2025 | 2025 | LEGATO (OMR, titre NV) | NV | arXiv | OMR | 1 | non | NV | arXiv:2506.19065 |
| chatmusician-2024 | 2024 | ChatMusician: Understanding and Generating Music Intrinsically with LLM | Yuan et al. | ACL 2024 (NV) | LLM ABC | 1 | non | NV | arXiv:2402.16153 |
| abceval-2025 | 2025 | ABC-Eval (titre NV) | NV | arXiv | évaluation LLM symboliques | 1 | non | NV | arXiv:2509.23350 |
| midillama-2026 | 2026 | MIDI-LLaMA (titre NV) | NV | arXiv | LLM MIDI | 1 | non | NV | arXiv:2601.21740 |
| lilypondllm-2026 | 2026 | LilyPond LLM benchmark (titre NV) | NV | arXiv | LLM et gravure | 1 | non | NV | arXiv:2606.08722 |
| partitura-2022 | 2022 | Partitura: A Python Package for Symbolic Music Processing | Cancino-Chacón et al. | MEC 2022 | outillage | 2 | non | Apache-2.0 (NV) | arXiv:2206.01071 |
| graphmuse-2024 | 2024 | GraphMuse: A Library for Symbolic Music Graph Processing | Karystinaios, Widmer | ISMIR 2024 LBD (NV) | outillage GNN | 1 | non | NV | arXiv:2407.12671 |

## I. Rendu expressif, données synthétiques, lisibilité

| id | année | titre | auteurs | lieu | thème | pert. | lu | code / poids / données (licences) | lien |
|---|---|---|---|---|---|---|---|---|---|
| virtuosonet-2019 | 2019 | VirtuosoNet: A Hierarchical RNN-based System for Modeling Expressive Piano Performance | Jeong, Kwon, Kim, Lee, Nam | ISMIR 2019 | rendu expressif | 2 | non | code (licence NV) | — |
| dexter-2024 | 2024 | DExter: Learning and Controlling Performance Expression with Diffusion Models | Zhang et al. | arXiv | rendu expressif | 1 | non | NV | arXiv:2406.14850 |
| rencon-2025 | 2025 | RenCon 2025 (rendu expressif, compétition) | NV | arXiv | rendu | 1 | non | NV | arXiv:2605.02059 |
| pianokontext-2026 | 2026 | PianoKontext (titre NV) | NV | arXiv | rendu | 1 | non | NV | arXiv:2606.12282 |
| peransformer-2025 | 2025 | Peransformer (titre NV) | NV | arXiv | rendu | 1 | non | NV | arXiv:2510.10175 |
| disentangle-2025 | 2025 | Disentangled joint expressive rendering and performance-to-score (titre NV) | Zeng, Zhao, Wang | ICLR 2026 | rendu + MIDI→partition | 2 | non (résumé) | NV | arXiv:2509.23878 |
| midivalle-2025 | 2025 | MIDI-VALLE (titre NV) | NV | arXiv | synthèse audio piano | 1 | non | NV | arXiv:2507.08530 |
| simplification-2025 | 2025 | Difficulty-Controlled Simplification of Piano Scores with Synthetic Data | Ramoneda, Parada-Cabaleiro, Jeong, Serra | arXiv | simplification | 2 | oui | annoncé (non localisé) | arXiv:2511.16228 |
| difficulty-2025 | 2025 | Piano difficulty estimation (titre NV) | NV | arXiv | difficulté | 1 | non | NV | arXiv:2509.16913 |
| reduction-2025 | 2025 | Piano reduction (titre NV) | NV | arXiv | réduction pour piano | 1 | non | NV | arXiv:2512.21324 |
| fingering-2026 | 2026 | Piano fingering (titre NV) | NV | arXiv | doigtés | 1 | non | NV | arXiv:2609.28787 |
| verovio | 2014- | Verovio: engraving library | Pugin et al. | logiciel | gravure | 2 | non | LGPL-3.0 | verovio.org |

Total : voir le décompte en tête de `README.md`.
