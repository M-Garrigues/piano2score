# 03 — Existant, ingestion, évaluation, cible Rust serverless

*Recherche faite le 12 décembre 2026. Projet piano2score : vidéo YouTube de piano solo → audio → MIDI → partition → PDF.*

> **Légende de fiabilité**
> - ✅ **vérifié** : lu directement à la source primaire (dépôt GitHub, PyPI, documentation officielle, ou fichier téléchargé/interrogé pendant cette recherche).
> - 🟡 **secondaire** : trouvé dans des résultats de recherche web (agrégateurs, presse, extraits), pas relu à la source.
> - ❌ **non vérifié** : de mémoire ou déduit. À confirmer.
>
> **Limite réseau de cette session** (important pour le banc d'essai, voir §3.6) : `github.com` (API de recherche, `raw.githubusercontent.com`, wiki), `storage.googleapis.com` et `pypi.org` répondent. En revanche **`huggingface.co`, `zenodo.org`, `arxiv.org`** et les sites des éditeurs (klang.io, songscription.ai, lunaverus.com, musicradar.com) ont été **refusés par le proxy (HTTP 403)**. Hugging Face **n'est donc pas autorisé** dans notre réseau actuel. Les informations sur ces sites viennent de moteurs de recherche (🟡).

---

## Synthèse et recommandations

1. **Le marché est occupé mais pas résolu.** Klangio Piano2Notes, Songscription, Ivory, AnthemScore et PianoConvert font tous audio (souvent YouTube) → PDF/MIDI/MusicXML pour 6 à 25 $/mois. Les tests indépendants convergent : **les notes sont plutôt bonnes, le rythme, la mesure et la séparation des mains restent faibles**. MusicRadar, par exemple, juge Klangio « loin d'un transcripteur humain ». On peut donc se différencier sur l'étape *performance → partition* (quantification, mesure, mains, voix) et sur la gravure, pas sur l'audio → MIDI, que les modèles ouverts font déjà très bien.
2. **Pour l'open source de bout en bout, l'architecture de référence est yt-dlp + deno → ffmpeg 44,1 kHz mono → Transkun → séparation des mains et tonalité → MuseScore ou LilyPond.** C'est celle de `thanhpt1110/piano-2-sheet` (MIT). Les projets les plus visibles, comme Oh-Sheet (418★), utilisent Basic Pitch, qui est généraliste et moins bon en piano. Aucun projet ouvert ne se démarque sur la qualité de partition.
3. **Ingestion : yt-dlp est indispensable mais fragile.** Il exige depuis fin 2025 un runtime JS (Deno recommandé) et le paquet `yt-dlp-ejs`. Certains clients exigent un PO token. Il a publié 14 versions stables en 2026, dont des correctifs urgents comme celui du 19/08/2026. **Les IP de datacenter, donc le serverless, sont souvent bloquées par YouTube.** L'API doit donc accepter d'abord un **fichier audio envoyé par l'utilisateur**, et traiter le lien YouTube comme une option « au mieux ».
4. **Banc d'essai : on peut le faire tout de suite, sans Hugging Face ni Zenodo.** Il s'appuie sur MAESTRO v3 (Google Storage, extraction fichier par fichier par requêtes HTTP Range) et sur ASAP/(n)ASAP (GitHub). Nous avons calculé que **74 interprétations audio ASAP (39 œuvres) sont dans la partition *test* de MAESTRO v3**. Ce sont des paires audio + partition MusicXML que les modèles n'ont pas vues à l'entraînement. Métriques : `mir_eval` pour les notes, MV2H, `musicdiff`/OMR-NED et MUSTER pour la partition, facteur temps réel (RTF) pour la vitesse.
5. **Licences : attention, presque tous les jeux de données sont non commerciaux** (CC BY-NC-SA : MAESTRO, ASAP, ACPAS, MAPS). Côté code, Transkun, Basic Pitch, MT3 et Aria-AMT sont permissifs. YourMT3 est sous GPL-3, et les poids de MuScriptor sont non commerciaux. Pour le rendu, Verovio est sous LGPL-3, MuseScore et LilyPond sous GPL-3. L'usage serveur sans distribution du logiciel est en général acceptable, mais il faut le faire valider.
6. **Rust serverless : c'est faisable avec un modèle exportable en ONNX et le crate `ort`.** Un export ONNX communautaire de Transkun existe déjà (environ 53 Mo, décodage semi-CRF à réécrire). AWS Lambda (CPU, 15 min, 10 Go) suffit si le RTF CPU est raisonnable. Cloudflare Workers ne convient pas à l'inférence (128 Mo de mémoire). Les GPU de Fly.io ont disparu le 1er août 2026. Pour le GPU serverless : Cloud Run GPU (L4) ou Modal. **Côté Python, il faut éviter que la logique de partition dépende de music21 ou de MuseScore** : il vaut mieux produire notre propre représentation, sérialisée en MusicXML ou MEI, puis la graver avec Verovio, qui a des bindings Rust.

---

## Volet 1 — Existant

### 1.1 Produits commerciaux

| Produit | Entrées | Gratuit | Prix payant | Exports | Qualité rapportée | Fiabilité |
|---|---|---|---|---|---|---|
| **Klangio Piano2Notes** (DE) | Upload, enregistrement, **lien YouTube** (fiche Google Play) | Démos illimitées, **20 premières secondes** (30 s selon une ancienne fiche App Store) | App Store US : Pro **9,99 $/mois ou 99,99 $/an**. Packs de jetons (10 jetons ≈ 9,99 $). Prix variables selon le pays (74,88 $/an cité ailleurs). Transcription Studio (multi-instruments) à partir de **4 £/mois** (Sound on Sound, 23/03/2026) | PDF, MIDI, MusicXML (aperçu en démo) | MusicRadar sur Transcription Studio : « nowhere near the accuracy and reliability of a skilled human transcriber ». Utilisateurs MuseHub : notes justes, **mains non séparées, rythme approximatif**. La revue sspai le classe derrière Songscription et AnthemScore | 🟡 |
| **Songscription** (US, lancé en juin 2025, TechCrunch) | Upload MP3, WAV, FLAC, AAC, M4A, MP4, MOV, WebM ; **liens YouTube, TikTok et Instagram** ; import MIDI et MusicXML | 30 s illimitées + 10 transcriptions de 3 min par mois (5 par jour au maximum) | Plus ≈ 8,33 $/mois en annuel (99,90 $/an) ; Pro ≈ 24,99 $/mois (299,90 $/an) selon un agrégateur. Jusqu'à 15 min par fichier | PDF, MIDI, MusicXML, tablatures. Éditeur intégré, doigtés automatiques | MusicRadar : la meilleure transcription parmi leurs essais sur un morceau, mais un rythme décalé sur un autre. Titre de la revue : « Humans will be doing all the serious music transcription for the foreseeable future ». L'éditeur publie lui-même beaucoup de comparatifs, donc biaisés | 🟡 (prix non vérifiés) |
| **Ivory** (web + iPhone, 2025) | Enregistrement, upload, **lien YouTube** | 100 enregistrements par mois, **45 s** chacun (revue de mars 2026) | ≈ 6 $/mois (AlternativeTo) | PDF, MusicXML, MIDI. Séparation des mains colorée, accords, « quantification intelligente », mode Learn | Peu de tests indépendants. « Conçu pour le piano solo, meilleur sur un enregistrement propre » | 🟡 |
| **AnthemScore 6** (Lunaverus) | Fichiers audio (logiciel de bureau hors ligne) + AnthemScore Web (abonnement) | Essai de 30 jours, **30 s par morceau** | Achat unique : **Lite 29 $, Professional 39 $, Studio 99 $** (traitement par lots), selon TechBloat, non confirmé sur le site officiel | PDF (Lite) ; MusicXML et MIDI (Pro et plus) ; éditeur avec spectrogramme | Réputé fort en piano solo (revues d'agrégateurs). Classé parmi les meilleurs par sspai | 🟡 |
| **ScoreCloud** (Doremir) | Audio, MIDI | ? | Prix non trouvés | MusicXML, PDF | sspai rapporte un **taux d'erreur élevé** en polyphonie. Produit plutôt orienté mélodie et notation | ❌ / 🟡 |
| **PianoConvert** (La Touche Musicale) | Audio | 30 premières secondes | Sources incohérentes : de 4 €/mois (annuel) à 9–29 $/mois. Offre « à vie » sur StackSocial | PDF, MIDI ? | Revendique « jusqu'à 97 % » (chiffre de l'éditeur). **Aucun avis indépendant** trouvé | 🟡 |
| **Melodyne 5** (Celemony) | Audio dans un DAW | — | Editor et plus (prix non vérifié) | **MIDI seulement**, pas de partition | Polyphonique (DNA). Correct en texture claire, se dégrade avec la polyphonie (arrangerforhire). Ce n'est pas un concurrent direct | 🟡 |
| **StaffPad Piano Capture** (Muse Group) | Micro de la tablette, import audio | — | Application ≈ 89,99 $ (iPad, Surface) | Partition StaffPad | Inférence **sur l'appareil**, seconde passe puis « mise au propre » de la partition. Lancé en 2023, pas de nouveauté 2026 trouvée | 🟡 |
| Nouveaux venus 2025-2026 (App Store) | DeepPiano, SunScore, Piano2Score (eMusicTeacher) ; **GrooveSheet SDK/CLI** (GitHub, actif le 08/12/2026, MIT, client d'un service payant) | ? | ? | ? | Aucun test trouvé | ❌ |

**Ce qui différencie les meilleurs (d'après les revues et l'analyse des pipelines) :**
1. Un **modèle spécialisé piano**. Les modèles de type Transkun atteignent environ 98 de F1 sur les attaques (onsets) sur MAESTRO, contre environ 96 pour MT3. Les modèles généralistes comme Basic Pitch sont nettement en dessous sur le piano.
2. **L'étape performance → partition**, là où les produits échouent le plus : tempo et mesure, quantification, armure et modulations, **séparation main droite / main gauche**, voix, liaisons, n-olets.
3. La **qualité de gravure**. Les pipelines ouverts qui sortent un bon rendu passent par MuseScore ou LilyPond. Selon *A Dual Evaluation for Music Transcription* (août 2026), les chaînes qui convertissent avec MuseScore obtiennent la meilleure similarité à l'écoute.
4. Un **éditeur** pour corriger vite (Songscription, AnthemScore, Ivory).
5. La **robustesse aux enregistrements réels** : réverbération, compression, pianos droits, prises live. Klangio le reconnaît en conseillant « un audio propre et brillant ».

**Idée de banc comparatif à coût nul** : soumettre les mêmes **extraits de 20 à 30 s** aux offres gratuites (Klangio 20 s, Songscription 30 s, Ivory 45 s, essai AnthemScore 30 s) et les noter avec le même protocole que nos sorties (§3.4).

### 1.2 Projets open source de bout en bout

Métadonnées GitHub ✅ (API de recherche GitHub, 12/12/2026). Qualité : ❌, aucun projet ne publie de métrique standard.

| Projet | ★ | Dernier push | Licence | Chaîne | Remarques |
|---|---|---|---|---|---|
| [Oh-Sheet-Team/oh-sheet](https://github.com/Oh-Sheet-Team/oh-sheet) | 418 | 2026-05-18 | GitHub indique MIT, **mais le README affiche un badge « Proprietary »**, donc ambigu | YouTube → **Basic Pitch** (+ Demucs optionnel) → arrangement deux mains → music21 → MusicXML → **LilyPond** → PDF ; visionneuse OSMD | Le plus populaire. Vise *tout morceau* → arrangement piano, pas la transcription fidèle d'un piano solo. Modèle généraliste |
| [thanhpt1110/piano-2-sheet](https://github.com/thanhpt1110/piano-2-sheet) | 2 | 2026-06-20 | MIT | yt-dlp + **deno** + cookies → ffmpeg **44,1 kHz mono** → **Transkun** (CUDA ou CPU) → séparation des mains, tonalité et modulations (Krumhansl-Kessler + Viterbi), accords → **MuseScore** → MusicXML + PDF | **Le plus proche de notre cible.** Bonne base de lecture |
| [MoveBricksWorker/music_to_playable_piano_score](https://github.com/MoveBricksWorker/music_to_playable_piano_score) | 4 | 2026-10-11 | NOASSERTION | Demucs + Transkun + SheetSage2 → MusicXML, MIDI, PDF | Vise des mixages. **Métriques de jouabilité intéressantes** (accords trop larges > 19 demi-tons, plus de 5 attaques simultanées, mélodie conservée), vérifiées en CI sur le MusicXML final |
| [SleepyLGod/oh-my-score](https://github.com/SleepyLGod/oh-my-score) | 20 | 2026-10-25 | MPL-2.0 | MP3/WAV → `piano-onnx` ou `basic-pitch` (mode comparaison) → nettoyage MIDI, « Smart Score » | Moteur piano en **ONNX**, ce qui est pertinent pour Rust |
| Batuhanalperen/hear-say | 7 | 2026-11-10 | MIT | Audio → MIDI → partition piano en local | Pas étudié |
| Blueman-Liu/ScoreForge | 3 | 2026-03-31 | MIT | MP3 ou MIDI → PDF via MuseScore | Pas étudié |
| mwojick/audio-pond | 2 | 2025-04-03 | — | YouTube ou audio → **LilyPond** | Pas étudié |
| simplysoup/yt-piano-transcription | 0 | 2026-11-05 | MIT | Piano solo YouTube → MIDI → MusicXML et PDF | Pas étudié |
| Synthesia → partition (41pha1/MIDI-Converter, edvein-rin/synthesia-video-converter, DeSynthesia…) | 9–78 | 2022–2024 | divers | **Lecture vidéo** (OpenCV) des barres qui tombent dans les tutoriels Synthesia | Autre modalité. Idée pour plus tard : beaucoup de vidéos YouTube de piano sont des Synthesia, dont la vidéo encode le MIDI exact |

**Briques de recherche** (pas des produits, mais réutilisables) :

| Brique | Rôle | Licence | Notes |
|---|---|---|---|
| [Transkun](https://github.com/Yujia-Yan/Transkun) (Yan & Duan) | Audio → MIDI piano | MIT ✅ | ≈ 98,3 de F1 onset sur MAESTRO (papier Rubato, 🟡). **Poids inclus dans la wheel PyPI** (`transkun` 2.0.1, 50,8 Mo ✅), donc sans dépendre de Hugging Face ou Zenodo. Entrée à **44,1 kHz**. Dernier push : 2024-11 |
| [piano_transcription_inference](https://github.com/qiuqiangkong/piano_transcription_inference) (ByteDance, Kong et al.) | Audio → MIDI + pédale | MIT ✅ | Le checkpoint est téléchargé **depuis Zenodo (bloqué chez nous)** ❌. Dépôt `bytedance/piano_transcription` archivé |
| [Basic Pitch](https://github.com/spotify/basic-pitch) (Spotify) | Audio → MIDI multi-instruments, léger | Apache-2.0 ✅ | **ONNX officiel** (`nmp.onnx`). Moins bon en piano dense ❌ |
| [hFT-Transformer](https://github.com/sony/hFT-Transformer) (Sony) | Audio → MIDI piano | NOASSERTION, à lire ✅ | |
| [MT3](https://github.com/magenta/mt3) / [YourMT3](https://github.com/mimbres/YourMT3) | Multi-instruments (multimodalité future) | Apache-2.0 / **GPL-3.0** ✅ | |
| [Aria-AMT](https://github.com/EleutherAI/aria-amt) (EleutherAI) | Seq2seq piano, présenté comme robuste | Apache-2.0 ✅ | Poids sur HF (bloqué) ❌ |
| **MuScriptor** (Kyutai/Mirelo, juillet 2026) | Multi-instruments ouvert, 100 M à 1,3 G paramètres | Code MIT, **poids CC BY-NC** 🟡 | F1 onset 60,4 contre 32,5 pour YourMT3+ sur leur test multi-instruments. Piste pour plus tard, non commerciale |
| [piano-a2s](https://github.com/wei-zeng98/piano-a2s) (Zeng et al., IJCAI 2024) | **Audio → partition de bout en bout** (Kern → MusicXML), entraîné sur données synthétiques puis affiné sur ASAP | Apache-2.0 ✅ | Poids sur Google Drive. Dépend de Humdrum, Verovio et MV2H |
| **Rubato** (Tamer et al., NeurIPS 2026) | Audio → partition **horodatée** (notation InterMo) | papier CC BY-NC-ND ; code ? | Meilleur OMR-NED mesuré dans *A Dual Evaluation…* (72,30) 🟡. Disponibilité du code non vérifiée ❌ |
| [MIDI2ScoreTransformer](https://github.com/TimFelixBeyer/MIDI2ScoreTransformer) (ISMIR 2024) | MIDI de performance → partition | **Aucune licence** ✅, donc inutilisable commercialement sans accord | |
| [PM2S](https://github.com/cheriell/PM2S) | MIDI de performance → partition (temps, mesure, mains, armure) | MIT ✅ | Réseau léger, probablement exportable en ONNX ❌ |
| DuET (arXiv 2610.21467), « Learned Musical-Time Coordinate » (arXiv 2610.29928) | Performance ou audio → partition, octobre 2026 | ? | À lire 🟡 |
| [music21](https://github.com/cuthbertLab/music21) / [partitura](https://github.com/CPJKU/partitura) | Manipulation de partitions et MusicXML | BSD-3 / Apache-2.0 ✅ | |
| [Verovio](https://github.com/rism-digital/verovio) / MuseScore / LilyPond / [OSMD](https://github.com/opensheetmusicdisplay/opensheetmusicdisplay) | Gravure | **LGPL-3.0** / GPL-3.0 / GPL-3.0 / BSD-3 ✅ | |

---

## Volet 2 — Ingestion

### 2.1 yt-dlp

| Point | État (décembre 2026) | Fiabilité |
|---|---|---|
| Licence | **Unlicense** (domaine public) ; `yt-dlp-ejs` sous Unlicense, MIT et ISC | ✅ (GitHub, PyPI) |
| Maintenance | 214 k★, push le 12/12/2026. **14 versions stables sur PyPI en 2026** (dernière : 2026.12.6). Correctifs urgents fréquents : des 403 généralisés le 17/08/2026, corrigés en 2026.08.19 | ✅ / 🟡 |
| **Runtime JS** | Obligatoire pour YouTube depuis **2025.11.12**. **Deno ≥ 2.3** recommandé et activé par défaut (bac à sable fichiers et réseau). Node ≥ 22 et QuickJS(-NG) en option ; Bun déprécié. Installation : `pip install -U "yt-dlp[default]"` (inclut `yt-dlp-ejs`, dont la version doit correspondre) | ✅ (wiki EJS, modifié le 12/07/2026) |
| **PO token** | Requis pour GVS sur `mweb`, `web_music`, `web_safari`…, et pour Subs + GVS sur `web` (formats SABR seulement). **Non requis pour `tv`** (cookies nécessaires sinon DRM), `web_embedded` et `android_vr`. Recommandation officielle : plugin **bgutil-ytdlp-pot-provider** (GPL-3.0, 939★), avec `yt-dlp-getpot-wpc` en repli. L'extraction manuelle est déconseillée (jetons liés à l'ID de la vidéo). Sans jeton : 403, ou **blocage du compte ou de l'IP** | ✅ (wiki PO Token Guide, 12/07/2026) |
| Cookies | Utiles, voire nécessaires depuis un datacenter, mais **risque pour le compte utilisé**. Ne jamais utiliser un compte personnel | 🟡 |
| **IP de datacenter** | Nombreux rapports en 2026 de « Sign in to confirm you're not a bot » sur les IP cloud, **même avec des cookies**. Le contournement courant est un proxy résidentiel (coûteux et juridiquement délicat) | 🟡 |

**Conséquences pour l'architecture :**
- Démonstrateur local : `yt-dlp[default]` + Deno, ça suffit.
- Production : l'**upload de fichier** doit être l'entrée principale. YouTube passe par un **worker d'ingestion isolé** (conteneur yt-dlp + Deno + plugin PO token), mis à jour automatiquement chaque semaine, avec repli possible vers un proxy. Il faut prévoir des pannes de quelques jours.
- Alternatives : **RustyPipe** (client Innertube en Rust, version 0.11.4, activité en juin 2026, avec un binaire `rustypipe-botguard` fait d'un Deno allégé et de JSDOM ; licence non vérifiée ❌). Elle est utile si l'on veut tout faire en Rust, mais sa communauté est bien plus petite que celle de yt-dlp. Autres pistes : `pytubefix` ou NewPipeExtractor (non étudiés ❌). Les services tiers de téléchargement sont déconseillés (juridique, fiabilité).

### 2.2 ffmpeg

- Par défaut **LGPL-2.1+**. Il devient **GPL-2+** avec `--enable-gpl` (libx264, etc.), et **non redistribuable** avec `--enable-nonfree` (✅ [ffmpeg.org/legal](https://www.ffmpeg.org/legal.html)). Beaucoup de builds statiques « prêts à l'emploi » sont compilés en GPL ❌. Pour nous, seul le décodage audio compte, donc **un build LGPL sans x264/x265 suffit**.
- Exécuté côté serveur sans être distribué, ffmpeg ne déclenche pas d'obligation de copyleft (même en GPL). En revanche, si on distribue un binaire (application de bureau, SDK), il faut respecter la LGPL : lien dynamique, sources disponibles, ligne `configure` publiée.
- Alternative Rust : **symphonia** (MPL-2.0) décode MP3, AAC, FLAC, WAV et Vorbis. **Le support d'Opus, le format audio YouTube par défaut, est à vérifier** ❌. Pour se passer de ffmpeg côté Rust, on peut demander à yt-dlp le format AAC/M4A (itag 140) au lieu d'Opus (itag 251).

### 2.3 Format audio optimal

| Modèle | Fréquence attendue | Fiabilité |
|---|---|---|
| Transkun | **44,1 kHz** (« inputs must be converted to 44100Hz ») | 🟡 (doc Transkun citée) ; piano-2-sheet utilise 44,1 kHz mono ✅ |
| ByteDance piano_transcription, hFT-Transformer, MT3/YourMT3, Aria-AMT | 16 kHz | ❌ (de mémoire) |
| Basic Pitch | 22,05 kHz | ❌ (de mémoire) |

**Recommandation :**
1. Télécharger `bestaudio` **sans réencodage** (`-f bestaudio`). En général, c'est de l'Opus à environ 130–160 kb/s en 48 kHz, ou de l'AAC à 128 kb/s en 44,1 kHz ❌. Chaque réencodage avec perte ajoute des artefacts.
2. Produire **un maître canonique** : PCM **mono 44,1 kHz, float32 ou 16 bits, en WAV ou FLAC**. Le mono se fait par moyenne L+R (la transcription piano est mono). On normalise seulement en crête, à −1 dBFS, sans compression ni `loudnorm` agressif. On peut retirer les silences de début et de fin.
   `ffmpeg -i in.webm -vn -ac 1 -ar 44100 -c:a pcm_s16le master.wav`
3. Rééchantillonner **en mémoire**, selon le modèle, avec un rééchantillonneur de qualité (soxr en Python, crate `rubato` en Rust).
4. Garder la version stéréo de côté pour d'éventuels usages futurs (séparation de sources, autres instruments).

### 2.4 Juridique et CGU (à signaler, ce n'est pas un avis juridique)

- **CGU YouTube** : télécharger est interdit « sauf autorisation expresse du Service » ou accord écrit préalable ([youtube.com/terms](https://www.youtube.com/terms)) 🟡. L'API YouTube Data ne permet pas de récupérer l'audio.
- **États-Unis, DMCA §1201** : selon Chambers (mai 2026), **plus de 20 procès** visent des outils automatisés de téléchargement YouTube pour contournement de mesures techniques. Pas de jurisprudence établie 🟡. Précédent : la demande de retrait de youtube-dl par la RIAA en 2020, et une décision allemande.
- **Droit d'auteur sur l'œuvre** : sortir une partition d'une œuvre protégée revient à reproduire ou adapter cette œuvre, **indépendamment de la légalité du téléchargement**. En usage commercial, il faut une licence de droits d'impression ou laisser la responsabilité à l'utilisateur (CGU, pas de stockage ni de partage des partitions). En France, l'exception de copie privée suppose une source licite ❌. Les œuvres du domaine public (Bach, Chopin, Satie, Debussy…) posent moins de problèmes, mais **l'enregistrement** peut rester protégé.
- **Recommandation** : en démonstrateur, utiliser des œuvres du domaine public et des enregistrements sous licence libre ou nos propres enregistrements. En production commerciale, faire de l'upload par l'utilisateur la norme et **consulter un juriste** avant de proposer l'entrée YouTube.

---

## Volet 3 — Évaluation

### 3.1 Les trois métriques

| Critère | Ce qu'on mesure | Outils | Remarque |
|---|---|---|---|
| **1. Qualité de transcription** (audio → MIDI) | F1 au niveau des notes : **onset** (tolérance de 50 ms), **onset + offset** (offset à 20 % ou 50 ms), avec ou sans vélocité ; précision et rappel | [`mir_eval`](https://github.com/mir-evaluation/mir_eval) 0.8.2, MIT ✅ (`mir_eval.transcription`, `transcription_velocity`) | Il faut un MIDI de référence aligné : MAESTRO, (n)ASAP. Référence de l'état de l'art sur MAESTRO : onset F1 ≈ 96–98, onset + offset ≈ 90–93 (Transkun 93,5) 🟡 |
| **2. Qualité de partition** | (a) **MV2H** : multi-pitch, voix, mesure, valeurs de notes, harmonie, plus un score global. Il existe une version pour partitions non alignées. (b) **OMR-NED** via `musicdiff` : distance d'édition normalisée sur les symboles de notation, détaillée par catégorie. (c) **MUSTER** : taux d'erreur de hauteur, notes manquantes ou en trop, onset, offset, **voix et main** (« MeanER »). (d) **Règles de présentation** à coder nous-mêmes : armure correcte, chiffrage de mesure correct, nombre de mesures par rapport à la référence, part de notes dans la bonne portée, densité de n-olets, liaisons et silences « parasites », accords injouables (> 19 demi-tons dans une main), nombre de pages. (e) **Note humaine** d'un pianiste de 1 à 5 : lisibilité et jouabilité | [MV2H](https://github.com/apmcleod/MV2H) (Java, MIT ✅) ; [`musicdiff`](https://github.com/gregchapman-dev/musicdiff) 6.0 (MIT selon PyPI ✅, GitHub indique NOASSERTION) ; [MUSTER](https://amtevaluation.github.io) (Nakamura et al., ICASSP 2018 ❌ attribution ; binaires C++) ; `partitura` ou `music21` pour les règles | *A Dual Evaluation…* (2026) recommande **OMR-NED pour la notation** et une similarité **à l'écoute** en complément, car MUSTER classe les systèmes de façon instable. « ScoreSimilarity » (Cogliati & Duan, ISMIR 2017 ❌) n'a pas été trouvé sur GitHub : on l'abandonne au profit de musicdiff |
| **3. Vitesse** | **RTF** (temps de calcul / durée audio) par étape : téléchargement, décodage, transcription, partition, gravure ; temps de bout en bout pour 5 min d'audio ; **démarrage à froid** ; **pic de mémoire** ; coût par minute d'audio | `time.perf_counter`, `/usr/bin/time -v`, `psutil` | À mesurer sur CPU 2 vCPU (proche de Lambda) et sur GPU (T4 ou L4) |

### 3.2 Jeux de données

| Jeu | Contenu | Hébergement / URL | Taille | Licence | Accès depuis notre réseau |
|---|---|---|---|---|---|
| **MAESTRO v3.0.0** | ≈ 200 h de piano Disklavier, audio + MIDI aligné à ≈ 3 ms. 1 276 interprétations (train 962, validation 137, **test 177 ≈ 20 h**) | `https://storage.googleapis.com/magentadata/datasets/maestro/v3.0.0/` : `maestro-v3.0.0.zip` (**108,4 Go**), `maestro-v3.0.0-midi.zip` (**58 Mo**), `.csv`, `.json` | voir à gauche | **CC BY-NC-SA 4.0** ❌ (de mémoire, à confirmer sur magenta.tensorflow.org) | ✅ **OK**. Les requêtes HTTP Range fonctionnent (206 testé), donc on peut **extraire seulement les WAV voulus** du zip avec `remotezip` (PyPI, MIT) au lieu de télécharger 108 Go |
| MAESTRO v2.0.0 | Version attendue par le script ASAP | même dépôt, `v2.0.0/maestro-v2.0.0.zip` (110 Go) | | idem | ✅ OK. Inutile en pratique : les chemins audio d'ASAP existent tels quels dans la v3 ✅ (vérifié) |
| **ASAP** | 222 partitions **MusicXML + MIDI de partition**, 1 067 interprétations MIDI dont **519 avec audio** (tirées de MAESTRO), annotations de temps, mesures, armures | [github.com/fosfrancesco/asap-dataset](https://github.com/fosfrancesco/asap-dataset) (audio via MAESTRO) | ≈ 100 Mo hors audio ❌ | **CC BY-NC-SA 4.0** ✅ | ✅ OK |
| **(n)ASAP** | ASAP + **alignements note à note** partition ↔ interprétation (plus de 7 M notes, ≈ 100 h) | [github.com/CPJKU/asap-dataset](https://github.com/CPJKU/asap-dataset) | | hérite d'ASAP ❌ | ✅ OK (README lu) |
| ACPAS | 2 189 interprétations, 179,8 h : sous-ensemble réel (MAPS + MAESTRO, 578 interprétations) et synthétique (Kontakt). **Partitions MIDI seulement** (voix non vérifiées) | Zenodo 5569680 (réel) et 5569818 (synthétique) ; métadonnées sur [GitHub](https://github.com/cheriell/ACPAS-dataset) | ? | CC BY-NC-SA 4.0, **accès sur demande** 🟡 | ❌ **Zenodo bloqué** + formulaire. Peu utile : redondant avec ASAP pour la partie réelle |
| MAPS | ≈ 31 Go, piano Disklavier et synthétique, sous-ensembles ENSTDkCl et ENSTDkAm | [adasp.telecom-paris.fr](https://adasp.telecom-paris.fr/resources/2010-07-08-maps-database) | 31 Go | CC BY-NC-SA 2.0 FR 🟡 | ❌ lien de téléchargement historiquement peu fiable, sur demande. **On le saute** |
| **ATEPP** | ≈ 1 000 h, 49 pianistes « réels » (enregistrements commerciaux), MIDI **transcrits automatiquement** (pas une vérité terrain), **MusicXML pour ≈ 43 %** des pistes | [github.com/tangjjbetsy/ATEPP](https://github.com/tangjjbetsy/ATEPP) (≈ 212 Mo après acceptation d'un avertissement ; copie Zenodo v1.1.0) | 212 Mo, sans audio | **CC BY 4.0** ✅ | 🟡 GitHub OK, lien de l'archive à vérifier. **L'audio n'est pas fourni** (identifiants vers des enregistrements commerciaux ❌) |
| Enregistrements réels style YouTube + partitions | Pas de jeu standard. *A Dual Evaluation…* (2026) a construit **230 enregistrements tirés d'ATEPP** (23 œuvres, 30 interprètes, ≤ 3 min). Le jeu « YouTube Score Video » est faiblement aligné. Attention : **26 % des paires IMSLP/YouTube ont des reprises non concordantes** | papiers arXiv 2608.04511, 2309.12158 | | | ❌ à construire nous-mêmes (§3.4, banc C) |
| Pour plus tard (autres instruments) | Slakh, URMP, GuitarSet, MuseSyn (Zenodo, sur demande) | | | variées | |

**Hugging Face** : il n'est pas mentionné comme hébergement *principal* des jeux de référence ci-dessus. Il héberge en revanche des **poids de modèles** (Aria-AMT, MuScriptor, exports ONNX communautaires de Transkun et Basic Pitch). Comme il est **bloqué** dans notre réseau, on privilégie les modèles livrés via PyPI ou GitHub (Transkun, Basic Pitch). Sinon, il faut faire ajouter `huggingface.co` (et `zenodo.org`) à la liste blanche.

### 3.3 Fait utile vérifié : le recouvrement ASAP / test MAESTRO

En croisant `asap-dataset/metadata.csv` avec `maestro-v3.0.0.csv` (✅ calculé le 12/12/2026), on obtient les répartitions suivantes pour les 519 interprétations audio d'ASAP : **train 399, validation 46, test 74**. Les splits v2 et v3 sont identiques. Les **74 interprétations de test couvrent 39 œuvres** (Bach, Beethoven, Chopin, Debussy, Liszt, Rachmaninov, Schubert, Schumann). Elles n'ont pas été vues à l'entraînement par les modèles entraînés sur MAESTRO, comme Transkun. **C'est notre ensemble d'évaluation audio → partition.**

### 3.4 Protocole de banc d'essai proposé (léger, à refaire à chaque version)

**Banc A — Transcription (audio → MIDI), ≈ 1 h d'audio**
- 12 interprétations du split **test de MAESTRO v3**, extraites par `remotezip`, de styles variés (baroque, classique, romantique, impressionniste, virtuose) et de 2 à 7 min chacune.
- Variante « dégradée » des mêmes fichiers pour simuler YouTube : réencodage Opus 128 kb/s puis AAC 128 kb/s, réverbération légère, bruit à 30 dB de rapport signal/bruit, mono.
- Métriques : `mir_eval` F1 onset, onset + offset, onset + offset + vélocité.
- **Seuils indicatifs** : onset F1 ≥ **0,95** sur l'audio propre et ≥ **0,90** sur l'audio dégradé ; onset + offset ≥ **0,80**.

**Banc B — Partition (audio → MusicXML), 12 œuvres ASAP ∩ test MAESTRO**
- Choix proposé (durée du fichier MAESTRO entre parenthèses ; ASAP découpe parfois) : Bach Prélude BWV 862 et Fugue BWV 858 (227 s) ; Beethoven, premiers mouvements des Sonates n° 5 op. 10/1 (`5-1`, 272 s), n° 10 op. 14/2 (`10-1`, 279 s) et n° 16 op. 31/1 (`16-1`, 281 s) (dossiers ASAP) ; Chopin Étude op. 10/12 (155 s), Polonaise op. 53 (380 s) ; Debussy *Pour le piano* I ; Liszt Étude de concert S145/2 (155 s) ; Rachmaninov Prélude op. 23/6 (167 s) ; Schubert Impromptu D899/4 (401 s) ; Schumann Toccata (293 s).
- Métriques : **MV2H** (score global et ses 5 composantes), **OMR-NED** (`musicdiff`), MUSTER (MeanER, erreurs de voix et de main) et nos **règles de présentation** (§3.1 d).
- **Note humaine** : un pianiste note 5 œuvres à l'aveugle (notre sortie, les sorties concurrentes, la référence), de 1 à 5, sur la lisibilité et la jouabilité.
- **Seuil « bon »** : impossible à fixer de façon absolue (peu de chiffres publics comparables). On propose donc : (1) faire **mieux que la base Transkun → import MIDI MuseScore** (ce que font les projets ouverts) sur MV2H et OMR-NED ; (2) **ne pas faire moins bien que le meilleur concurrent commercial** sur les extraits de 30 s ; (3) une note humaine moyenne ≥ 3,5/5 ; (4) armure et chiffrage justes sur au moins 10 des 12 œuvres.

**Banc C — « Vrai YouTube », 8 vidéos d'œuvres du domaine public**
- Satie *Gymnopédie n° 1* ; Bach Prélude en do BWV 846 ; Chopin Préludes op. 28 n° 4 et n° 20 ; Beethoven *Für Elise* ; Schumann *Träumerei* ; Mozart K. 545-1 ; Debussy *Clair de lune*. Les vidéos varient : piano à queue en studio, piano droit chez soi, live avec public, piano numérique.
- Références : MusicXML d'ASAP quand l'œuvre y figure (BWV 846, à vérifier ❌), sinon partitions du domaine public transcrites en MusicXML (MuseScore, IMSLP, à vérifier). **Attention aux reprises** : il faut aligner la structure (déplier ou non les reprises) avant de comparer.
- Métriques : MV2H en mode non aligné, OMR-NED et note humaine. Pas de F1 note à note, faute d'alignement.
- **Comparaison commerciale** : les 20 à 30 premières secondes de chaque vidéo passées dans Klangio, Songscription, Ivory et l'essai AnthemScore.

**Banc D — Vitesse et coût** (sur les fichiers du banc B)
- RTF par étape et de bout en bout, temps de démarrage à froid, pic de RAM, sur **CPU 2 vCPU** et sur **GPU T4 ou L4**.
- **Seuils indicatifs** : pour 5 min d'audio, moins de 60 s de bout en bout sur GPU et **moins de 5 min sur CPU**, pour rester confortablement sous le plafond de 15 min de Lambda. Démarrage à froid sous 10 s.

**Livrable du banc** : un script `bench/run.py` qui produit un CSV (une ligne par fichier et par système) et un rapport Markdown. Les données sont mises en cache localement, hors dépôt git, à cause des licences NC.

### 3.5 Licences des données d'évaluation

MAESTRO, ASAP, (n)ASAP, ACPAS et MAPS sont **non commerciaux** (NC). Un banc d'essai interne de R&D dans une startup est une **zone grise**, car la clause NC vise « l'avantage commercial ». Il faut **ne pas redistribuer** ces données, **ne pas s'en servir pour entraîner** un modèle commercial sans avis juridique, et noter que **les poids de modèles entraînés sur MAESTRO** (presque tous) posent la même question pour un usage commercial ❌. ATEPP est en CC BY 4.0, mais sans audio.

### 3.6 Accès réseau : à faire ajouter si besoin

`huggingface.co` (poids Aria-AMT, MuScriptor, exports ONNX), `zenodo.org` (checkpoint ByteDance, ACPAS, ATEPP, MuseSyn), `arxiv.org` (lecture des papiers), `drive.google.com` (poids piano-a2s, non testé ❌).

---

## Volet 4 — Cible Rust serverless (bref)

### 4.1 Exécuter le modèle en Rust

| Option | Principe | Pour | Contre |
|---|---|---|---|
| **`ort`** ([pykeio/ort](https://github.com/pykeio/ort), Apache-2.0, 2,6 k★) | Bindings vers ONNX Runtime (C++) | Le plus mature. CPU, CUDA, CoreML… Toujours en **2.0.0-rc.13** (ORT 1.28), pas de 2.0 finale 🟡 | Embarque la bibliothèque ORT (taille du binaire à mesurer ❌) |
| **`tract`** ([sonos/tract](https://github.com/sonos/tract)) | Inférence ONNX/NNEF en Rust pur | Binaire petit, aucune dépendance native, CPU | Couverture des opérateurs et performances des transformers à valider ❌ |
| **`candle`** (HF, Apache-2.0, 21,6 k★) | Framework ML en Rust ; on **réécrit l'architecture** et on charge les poids (safetensors) | CUDA et Metal, contrôle total | Portage manuel du modèle |
| **`burn`** (Apache-2.0, 16,4 k★) | Framework Rust ; `burn-import` génère du code Rust à partir d'un ONNX | Backends wgpu, CUDA, CPU | Import ONNX parfois incomplet ❌ |

Briques existantes 🟡 : un **export ONNX de Transkun** en ≈ 53 Mo (HF `TuesdayCrowd/transkun-onnx`, partie transformer seulement, avec une spécification du **décodage semi-CRF à réécrire**). Le **`nmp.onnx` officiel de Basic Pitch** (post-traitement à porter). `oh-my-score` utilise déjà un moteur piano en ONNX. Un exemple de MT3 avec la boucle de décodage en Rust (OwnAudioSharp.Mt3).

**Règles à respecter dès le prototype Python, pour ne pas bloquer la suite :**
1. Choisir un modèle **exportable en ONNX** (opset ≥ 17, sans noyaux CUDA personnalisés). Le valider **dès la première semaine** : export, puis comparaison des sorties ONNX et PyTorch sur le banc A.
2. Mettre le **frontal audio** (STFT, mel ou CQT) **dans le graphe ONNX**, ou l'écrire en code simple et facile à porter (le crate `rustfft` suffit).
3. Garder le **décodage** (pic-picking, Viterbi ou semi-CRF) en **NumPy pur** et sans magie, pour le porter facilement.
4. Éviter les modèles **seq2seq autorégressifs** (MT3, Aria-AMT, Rubato) pour la v1 en CPU serverless : boucle de décodage, cache KV et coût CPU élevé ❌.
5. **Partition** : ne pas confier la logique (quantification, mesure, mains, voix) à `music21.makeNotation` ou à l'import MIDI de MuseScore, qui sont difficiles à reproduire en Rust. Il vaut mieux une **représentation interne à nous**, éventuellement avec un petit réseau type PM2S exportable en ONNX, puis un **sérialiseur MusicXML ou MEI maison**.

### 4.2 Gravure en Rust

- **Verovio** (C++, **LGPL-3.0**) via le crate [`verovio`](https://docs.rs/verovio) 0.3.x (cxx, C++20). Il charge MusicXML, MEI, Humdrum et ABC et produit du **SVG, PNG ou PDF** 🟡 (la 0.3.6 ne compilait pas sur docs.rs). Alternative : `verovioxide`. Autre voie pour le PDF : SVG → PDF avec le crate `svg2pdf` ❌.
- Qualité : Verovio est de bonne qualité, mais LilyPond et MuseScore sont généralement jugés plus soignés ❌. **À mesurer dans le banc B** (note humaine) : même MusicXML rendu par Verovio, MuseScore et LilyPond.
- Repli : un microservice conteneurisé **MuseScore CLI** (GPL-3, lourd : Qt et xvfb, environ des centaines de Mo ❌) ou LilyPond. Acceptable côté serveur.
- Côté client : **OSMD** (BSD-3) ou Verovio en WASM pour afficher la partition dans le navigateur et déporter la gravure.

### 4.3 Plateformes serverless

| Plateforme | Limites clés | GPU | Verdict |
|---|---|---|---|
| **AWS Lambda** | **15 min** maximum (fixe), 128 Mo à **10 240 Mo** de RAM (1 vCPU à 1 769 Mo, CPU proportionnel), image conteneur **10 Go**, /tmp jusqu'à 10 Go ✅ (docs AWS) | **Non** | OK pour l'inférence CPU d'un modèle ≤ 100 Mo si le RTF CPU est ≤ 1. Démarrage à froid à mesurer (chargement ORT + poids) |
| **Cloudflare Workers** | **128 Mo** de mémoire, CPU 5 min maximum (payant), bundle de 10 Mo ou 64 Mio selon les pages 🟡 | Non | **Inadapté à l'inférence**. Convient pour la passerelle d'API, l'authentification, la file d'attente et le stockage R2. Containers Cloudflare non étudiés ❌ |
| **Fly.io** | Machines OK | **GPU dépréciés, indisponibles après le 1er août 2026** 🟡 | CPU uniquement |
| **Modal** | Paiement à la seconde ; T4 ≈ 0,59 $/h, H100 ≈ 3,95 $/h (juin 2026) ; *memory snapshots* pour des démarrages à froid ≈ 5 s ; préemption possible 🟡 | Oui | Le plus simple pour un GPU au démarrage. SDK centré sur Python ; images Rust personnalisées possibles ❌ |
| **Google Cloud Run GPU** | GA en juin 2025 ; **L4 24 Go**, mise à zéro ; ≈ 5 s pour un GPU prêt ; minimum 4 CPU / 16 Gio 🟡 ; délai de requête maximum de 60 min ❌ | Oui | Bon compromis pour un conteneur Rust + `ort` CUDA. Réseau autorisé chez nous (*.googleapis.com) |

**Point bloquant transverse** : depuis **toutes** ces plateformes, le téléchargement YouTube risque d'être bloqué (IP de datacenter). Il faut donc **découpler** : (1) l'ingestion (worker yt-dlp, éventuellement derrière un proxy) ; (2) une **file d'attente** ; (3) la transcription (Lambda CPU ou Cloud Run GPU) ; (4) la gravure ; (5) le stockage temporaire (S3 ou R2, avec expiration).

---

## Sources principales

**Produits**
- Klangio Piano2Notes : https://klang.io/piano2notes · https://apps.apple.com/us/app/piano2notes/id1589420929 · https://play.google.com/store/apps/details?id=com.piano2notes · https://www.soundonsound.com/news/klangio-launch-transcription-studio · https://www.musicradar.com/music-tech/klang-io-promises-to-turn-audio-into-notated-transcriptions-lead-sheets-and-guitar-tabs-but-does-it-actually-work-klang-io-transcription-studio-review · https://musehub.com/en-mt/app/music-transcription-studio/reviews
- Songscription : https://songscription.ai/pricing · https://techcrunch.com/2025/06/30/songscription-launches-an-ai-powered-shazam-for-sheet-music · https://www.musicradar.com/music-tech/humans-will-be-doing-all-the-serious-music-transcription-for-the-foreseeable-future-songscription-review · https://www.techbloat.com/software/songscription/
- Ivory : https://bedroomproducersblog.com/2026/03/25/ivory-piano-app/ · https://alternativeto.net/software/ivoryapp/about
- AnthemScore : https://www.lunaverus.com/compareEditions · https://www.techbloat.com/software/anthemscore/ · https://dataconomy.com/tools/anthemscore-by-lunaverus/
- PianoConvert : https://latouchemusicale.crunch.help/en/piano-convert/what-price-of-a-sheet-music · https://www.gappsy.com/tools/pianoconvert/
- Melodyne : https://arrangerforhire.com/we-compared-automatic-audio-to-midi-transcription-tools-to-aural-transcription-by-a-music-arranger/
- StaffPad : https://www.soundonsound.com/news/staffpads-new-ai-powered-piano-capture
- Comparatifs (biaisés ou agrégateurs) : https://sspai.com/post/103825 · https://www.itechguides.com/compare/anthemscore-vs-piano2notes/

**Open source et recherche**
- https://github.com/Oh-Sheet-Team/oh-sheet · https://github.com/thanhpt1110/piano-2-sheet · https://github.com/MoveBricksWorker/music_to_playable_piano_score · https://github.com/SleepyLGod/oh-my-score
- https://github.com/Yujia-Yan/Transkun · https://pypi.org/project/transkun · https://github.com/qiuqiangkong/piano_transcription_inference · https://github.com/spotify/basic-pitch · https://github.com/EleutherAI/aria-amt · https://github.com/mimbres/YourMT3 · https://github.com/wei-zeng98/piano-a2s · https://github.com/cheriell/PM2S · https://github.com/TimFelixBeyer/MIDI2ScoreTransformer
- Rubato : https://arxiv.org/html/2605.24291 · https://neurips.cc/virtual/2026/poster/149838 ; *A Dual Evaluation for Music Transcription* : https://arxiv.org/pdf/2608.04511 ; MuScriptor : https://huggingface.co/papers/2607.08168 ; PianoPoet : https://arxiv.org/pdf/2612.11981 ; classement MAESTRO : https://www.sota2.com/research/sota/automatic-piano-transcription-on-maestro-v3-0-0-test

**Ingestion**
- https://github.com/yt-dlp/yt-dlp/wiki/EJS · https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide · https://github.com/yt-dlp/yt-dlp/issues/15012 · https://pypi.org/project/yt-dlp/ · https://github.com/Brainicism/bgutil-ytdlp-pot-provider
- IP de datacenter : https://dev.to/osovsky/i-was-building-a-cloud-video-service-youtube-turned-me-into-an-ip-trafficker-1l9o · https://github.com/yt-dlp/yt-dlp/issues/16747
- RustyPipe : https://codeberg.org/thetadev/rustypipe · https://docs.rs/crate/rustypipe-botguard/0.1.2/source/README.md
- ffmpeg : https://www.ffmpeg.org/legal.html
- Juridique : https://www.youtube.com/terms · https://chambers.com/articles/dmca-section-1201-claims-the-new-battleground-for-ai-and-data-scraping-litigation

**Évaluation**
- MAESTRO : https://magenta.tensorflow.org/datasets/maestro · https://storage.googleapis.com/magentadata/datasets/maestro/v3.0.0/maestro-v3.0.0.csv
- ASAP : https://github.com/fosfrancesco/asap-dataset · (n)ASAP : https://github.com/CPJKU/asap-dataset · https://transactions.ismir.net/articles/10.5334/tismir.149
- ACPAS : https://github.com/cheriell/ACPAS-dataset · https://zenodo.org/record/5569680 · MAPS : https://adasp.telecom-paris.fr/resources/2010-07-08-maps-database · ATEPP : https://github.com/tangjjbetsy/ATEPP
- mir_eval : https://github.com/mir-evaluation/mir_eval · MV2H : https://github.com/apmcleod/MV2H · https://arxiv.org/pdf/1906.00566 · MUSTER : https://amtevaluation.github.io · musicdiff : https://github.com/gregchapman-dev/musicdiff · OMR-NED : https://arxiv.org/pdf/2506.10488 · remotezip : https://pypi.org/project/remotezip/

**Rust et serverless**
- https://github.com/pykeio/ort · https://docs.rs/crate/ort/latest · https://github.com/sonos/tract · https://github.com/huggingface/candle · https://github.com/tracel-ai/burn
- https://huggingface.co/TuesdayCrowd/transkun-onnx · https://huggingface.co/daserge/basic-pitch-onnx
- https://docs.rs/verovio · https://docs.rs/crate/verovioxide/latest · https://github.com/rism-digital/verovio
- https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html · https://developers.cloudflare.com/workers/platform/limits · https://community.fly.io/t/gpu-migration-fly-io-gpus-will-be-deprecated-as-of-july-31-2026/27110 · https://modal.com/pricing · https://cloud.google.com/blog/products/serverless/cloud-run-gpus-are-now-generally-available · https://docs.cloud.google.com/run/docs/configuring/services/gpu
