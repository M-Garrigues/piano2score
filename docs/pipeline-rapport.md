# Rapport — démonstrateur de chaîne piano2score (déc. 2026)

Code : `src/piano2score/` (CLI `p2s`, API `piano2score.pipeline.run`). Installation et usage : `README.md`.

## 1. Résumé

- **La chaîne choisie fonctionne de bout en bout sur CPU** : ffmpeg → Transkun V2 → DuET → Verovio → PDF.
  Aucun plan B n'a été nécessaire pour DuET : il s'installe et tourne sur Python 3.13 + PyTorch CPU.
- **Partitions obtenues : lisibles et proches de l'original sur les passages réguliers.** Sur deux préludes
  de Chopin, l'armure, le chiffrage, le nombre de mesures et la séparation des mains sont justes. Les
  passages libres (ornements, cadences, fins de pièce) restent à relire (voir §4).
- **YouTube ne marche pas depuis cette machine** : YouTube y répond « Sign in to confirm you're not a bot »
  (blocage d'IP de datacenter). L'ingestion par URL a été validée avec une URL directe (archive.org), et
  l'ingestion de fichier avec un fichier local.
- **Vitesse** : sur une machine libre, environ 1,5 min pour 110 s d'audio (Transkun 57 s, DuET 32 s). Pendant
  les essais, la machine était partagée avec le banc d'essai (charge 8 à 11 sur 4 cœurs) : il a fallu adapter
  le nombre de fils, sans quoi les temps étaient multipliés par 5 à 15 (§3).
- **Gravure soignée et chapitrage (§7, §8)** : métadonnées réelles, 8va/8vb, tempos arrondis et clairsemés,
  pédale retirée de l'affichage, systèmes réguliers, pied de page. Un medley est découpé en morceaux, chacun
  transcrit par DuET avec sa propre tonalité, sa mesure et son tempo, puis réuni dans un PDF avec sommaire.
- **Mesure et armure (§10)** : Beat This! estime temps et premiers temps sur l'audio ; quand DuET a doublé la
  pulsation, la partition est refaite sur le MIDI étiré. Avec deux règles d'armure, l'OMR-NED du banc B passe de
  0,541 à **0,418**, l'armure juste de 8/12 à 11/12, le nombre de mesures juste de 8/12 à 10/12 (`bench/results/rapport-v2.md`).
- Il existe un **repli music21** (`--backend music21`, ou automatique si DuET échoue). Testé, il produit un PDF,
  mais de qualité nettement inférieure (§4.3).

## 2. Chaîne effectivement implémentée

| Étape | Module | Brique | Détails |
|---|---|---|---|
| Ingestion | `ingest.py` | yt-dlp 2026.12.06 (+ yt-dlp-ejs 0.9.0, Deno 2.9.9 installé par le paquet PyPI `deno`), ffmpeg 6.1.1 | URL : `bestaudio` sans ré-encodage, puis ffmpeg → `audio.wav` PCM 16 bits mono 44,1 kHz. Fichier local : ffmpeg directement (mp3, ogg, wav, mp4…) |
| Audio → MIDI | `transcribe.py` | Transkun 2.0.1, checkpoint « 2.0 » livré dans la wheel | Appel par l'API Python (la CLI `transkun` est cassée en 3.13, §5). Fils PyTorch adaptés à la charge |
| MIDI → partition | `score.py` | DuET (code `wei-zeng98/DuET` au commit `ba5a214`, poids `Wayne42/DuET` révision `27e1ed4`, « duet-epoch83-v1 », 428 Mo) | API `DuET.transcribe` avec le titre ; fenêtres de 32 s avec 8 s de contexte ; gravure « readable » intégrée (le rapport indique la version 1.3.1, le README de DuET annonce 1.3.2). Sorties brutes conservées dans `duet/` |
| Règles de gravure | `polish.py` | réglages du moteur de gravure DuET + retouches du MusicXML (ElementTree) | Voir §7 : métadonnées, 8va/8vb, clés, tempo, nuances, triolets, pédale, systèmes réguliers. Les hauteurs et attaques retenues par DuET ne sont pas modifiées |
| Chapitrage | `chapters.py` | pretty_midi | Voir §8 : MIDI découpé par morceau, DuET et gravure par morceau, livre avec sommaire |
| Mesure et armure | `beats.py`, `meter.py`, `keys.py`, `score.py` | Beat This! 1.1.0 (checkpoint `final0`) | Voir §10 : temps et premiers temps sur l'audio, second passage DuET sur le MIDI étiré si la pulsation est doublée, 2/4 ↔ 4/4, points `meter` ; armure : pas de modulation passagère, enharmonie lisible |
| Repli | `score.py:_run_music21` | music21 10.5 + pretty_midi | Tempo global par autocorrélation, grille à la double croche, mains séparées au do 4, tonalité par Krumhansl (pondérée par les durées) |
| Gravure | `engrave.py` | Verovio 6.4.1 → SVG ; cairosvg 2.9.1 → PDF par page ; pypdf 7.3 pour la fusion | A4, `scale` 40, systèmes imposés par le MusicXML (`breaks: line`), justification verticale, titre en gras, pied de page et « n / N » ajoutés au SVG. Police Leipzig extraite de Verovio pour cairo (§5) |

Fichiers produits : `audio.wav`, `performance.mid`, `score.musicxml`, `score.pdf`, `score-page1.png`,
`review.json` (liste des points incertains de DuET), `timings.json`, `source.json`, `run.json`, `duet/`.

## 3. Temps mesurés

Machine : 4 vCPU, 15 Go, sans GPU. **Attention, la plupart des mesures ont été prises pendant que le banc
d'essai faisait tourner Rubato et d'autres instances de `p2s` en parallèle.** La charge moyenne était de 8 à 11.

| Essai | Audio | Ingest | Transcribe | Score (DuET) | Engrave | Total | Conditions |
|---|---|---|---|---|---|---|---|
| Fichier local (Chopin op. 28 n° 4, Ilić) | 109,8 s | 0,3 s | **56,6 s** | **32 s** (CLI, chargement compris) | 0,04 s (rendu SVG) | ≈ 1,5 min | Début de session, machine peu chargée, 4 fils |
| idem, `p2s` complet | 109,8 s | 0,3 s | 448 s | 42,2 s | 1,4 s | 492 s (RTF 4,5) | Charge ≈ 8, Transkun sur 4 fils (sur-souscription) |
| URL archive.org (Chopin op. 28 n° 6, Musopen) | 108,2 s | 4,5 s | 665 s | 41,9 s | 1,2 s | 713 s (RTF 6,6) | Charge ≈ 10, Transkun sur 4 fils |
| Fichier local, `--stage midi` | 109,8 s | 0,9 s | **127,6 s** | — | — | 128,7 s | Charge ≈ 9,5, **Transkun sur 1 fil** (adaptation automatique) |
| Repli music21 (`--midi`) | 108,8 s | — | — | 8,8 s | 2,6 s | 11,5 s | Charge élevée |

Constats :
- **La sur-souscription des cœurs est catastrophique pour PyTorch sur CPU.** Avec 4 fils sur une machine déjà
  occupée, DuET n'avait pas fini la 1re de ses 4 fenêtres après plus de 10 min ; avec 1 fil, il termine en 45 s.
  DuET est autorégressif et enchaîne de petites multiplications de matrices, si bien que le parallélisme lui
  apporte peu. Réglages par défaut retenus : DuET sur **1 fil** (`P2S_DUET_THREADS`) ; Transkun sur
  « cœurs − charge moyenne », au minimum 1 (`P2S_THREADS` pour forcer). Gain mesuré sur Transkun sous charge :
  448 s → 128 s.
- Sur une machine libre, on reste **sous la cible « 5 min pour 5 min d'audio »**, à RTF ≈ 0,8 : Transkun ≈ 0,5×
  le temps réel, DuET ≈ 0,3×. La gravure est négligeable (≈ 1 s, dont l'essentiel en cairosvg).
- Le MIDI produit par Transkun n'est pas identique au bit près entre 1 et 4 fils : l'ordre des sommes en
  virgule flottante change, ce qui provoque de petites différences de décodage. Il faut en tenir compte dans le banc d'essai (fixer `P2S_THREADS`).
- Le premier appel de DuET télécharge 428 Mo depuis Hugging Face (≈ 6 s ici). Le chargement des modèles est
  compté dans les temps ci-dessus. Un service gardant les modèles en mémoire gagnerait quelques secondes.

## 4. Qualité observée des partitions

Les aperçus et les PDF se trouvent dans `out/` (non versionné) :
`out/chopin_local/score.pdf` (2 pages), `out/chopin_local/score-page1.png`, `out/chopin_local/page-2.png`,
`out/chopin_p6_url/score.pdf` (1 page), `out/chopin_p6_url/score-page1.png`,
`out/chopin_fallback/score-page1.png` (repli).

### 4.1 Chopin, Prélude op. 28 n° 4 en mi mineur (fichier local, enregistrement Ivan Ilić, Wikimedia Commons, CC BY 3.0)

Ce qui est juste :
- armure de mi mineur (1 dièse) et chiffrage en 4/4 avec levée de 3 temps ;
- **25 mesures plus la levée**, comme l'original : la mise en mesure tient sur toute la pièce, sans dérive
  entre les fenêtres de 32 s ;
- mains correctes : la mélodie (si–do, puis la–si…) est à la main droite, les accords répétés en croches à la
  main gauche, et le texte est très proche de la partition originale sur les mesures 1 à 11 et 13 à 15 ;
- indication de tempo (♩ = 59), *rit.* final, point d'orgue sur l'accord final, nuance *p*, pédale.

Problèmes concrets :
- **levée** : le si de la levée est écrit en noire pointée, avec un groupe croche + double croche peu naturel ;
- **mesures 12 et 16 à 18** (passage orné et sommet expressif) : triolets, groupes de triples croches et
  silences au milieu des figures, donc difficile à lire. Mesure 12, l'accord de la main gauche est suivi de
  silences, alors que l'original le tient ;
- **altérations** : dans les accords chromatiques de la main gauche, l'orthographe hésite entre mi♭ et ré♯,
  sol♯ et la♭. DuET signale lui-même **12 doutes d'orthographe** dans `review.json` (mesures 3, 6, 12, 14 à 17),
  plus 2 notes déplacées (mesures 11 et 19), 1 figure ternaire ou binaire (mesure 12) et 1 temps à 5–7 notes
  (mesure 16) ;
- mesure 23 : la main droite n'a qu'une pause, à vérifier ;
- présentation : la ligne de pédale de Verovio apparaît sous la 1re mesure de la main gauche et ressemble à un
  crochet de n-olet.

### 4.2 Chopin, Prélude op. 28 n° 6 en si mineur (URL archive.org, collection Musopen, CC0)

Ce qui est juste :
- si mineur (2 dièses), **3/4**, 26 mesures (comme l'original) ;
- **séparation des mains remarquable** : la mélodie à la main gauche, en clé de fa, et les croches répétées de
  la main droite sont bien placées, ce qui est un cas difficile pour une séparation naïve par hauteur ;
- rythme correct sur la quasi-totalité des mesures régulières.

Problèmes concrets :
- **fin de pièce** : les deux dernières mesures contiennent une blanche liée puis des silences, au lieu de
  l'accord final tenu avec point d'orgue ;
- mesures 7 et 8 : appoggiatures et petites notes inventées à partir d'arpèges ou d'un rubato, et pause
  intercalée à la main droite ;
- tempo « ♩ = 43 » inséré à la mesure 16, et nombreux *rit.* / *a tempo* : ils reflètent l'interprétation,
  pas le texte. C'est exact mais bruyant pour un lecteur ;
- les voix de la main droite mélangent les hampes haut et bas d'une mesure à l'autre ;
- `review.json` : 4 points. Deux « passages parallèles » : la main droite des mesures 1 et 12 a les mêmes notes que les mesures 9 et 13, mais pas le même rythme, et DuET propose de les aligner. Deux orthographes : la♯ ou si♭ aux mesures 16 et 19–20, mi♯ ou fa à la mesure 8.

### 4.3 Repli music21 (même MIDI que 4.1)

Le PDF sort et l'armure est juste après correction (mi mineur). En revanche, le tempo est estimé au double
(♩ = 126), les mesures ne correspondent à rien, la mélodie tenue est coupée par les accords suivants (une seule
voix par main) et des demi-soupirs sont partout. **On ne peut pas le présenter à un utilisateur** : c'est
seulement un filet de sécurité pour que la chaîne ne s'arrête pas. Si DuET devenait inutilisable (licence),
il faudrait le remplacer par PM2S ou par Beat This! + un modèle de partition, pas par ce repli.

### 4.4 Appréciation d'ensemble

Pour une pièce lente et régulière, la partition DuET + Verovio est **déjà jouable telle quelle**, avec
quelques corrections locales. C'est nettement mieux que la « quantification + règles » habituelle. Les erreurs
restantes se concentrent sur les passages rubato ou ornés, les fins de pièce et l'orthographe des accords
chromatiques. Ce sont justement les endroits que `review.json` signale en grande partie, ce qui confirme
l'intérêt d'une interface de relecture ciblée. Ces impressions reposent sur deux pièces lentes : il reste à
tester des pièces rapides (valses, études) et de la pop.

## 5. Échecs d'installation et contournements

| Problème | Cause | Contournement |
|---|---|---|
| `uv pip install torch` installe ~3 Go de bibliothèques CUDA (torch 2.15+cu132), même avec `--index-url` CPU en index principal | PyPI, en index secondaire, propose une version plus récente | `uv pip install --torch-backend cpu torch torchaudio` → torch 2.15.0+cpu |
| CLI `transkun` : `ModuleNotFoundError: No module named 'pkg_resources'` | `transcribe.py` de Transkun 2.0.1 importe `pkg_resources`, absent des setuptools récents et de Python 3.13 | Appel direct de l'API (`moduleconf` + `TransKun.transcribe`) dans `transcribe.py`, comme le fait DuET |
| PDF : « NO GLYPH » à la place de la noire du métronome | Verovio embarque sa police musicale en WOFF2 dans un `@font-face`, que cairosvg ignore | Extraction de Leipzig en OTF (fontTools + brotli) dans `~/.cache/piano2score/fonts`, déclarée à fontconfig via `FONTCONFIG_FILE` |
| DuET ou Transkun 5 à 15× plus lents | Sur-souscription OpenMP (4 fils sur des cœurs déjà occupés) | 1 fil pour DuET ; fils de Transkun adaptés à la charge ; variables `P2S_THREADS` et `P2S_DUET_THREADS` |
| **YouTube** : `WARNING: [youtube] 2WfaotSK3mI: Unable to download webpage: HTTP Error 429: Too Many Requests`, puis `ERROR: [youtube] 2WfaotSK3mI: Sign in to confirm you're not a bot. Use --cookies-from-browser or --cookies for the authentication.` | IP de datacenter bloquée. Le JS a pourtant été résolu (Deno et EJS fonctionnent, clients `tv`/`visionos` utilisés automatiquement) | **Non contourné.** Cookies, autres clients et plugin PO token n'ont pas été essayés dans cette session. Validation faite avec une URL directe (archive.org) et un fichier local |
| Wikimedia Commons : `HTTP Error 429: Too many requests` sur le 2e fichier (Gymnopédie n° 1 de Satie) | Limitation de débit par IP de upload.wikimedia.org | Essai Satie abandonné, remplacé par le Prélude n° 6 de Chopin sur archive.org (Musopen, CC0) |
| DuET | — | **Aucun problème** : `pip install -e third_party/DuET` sur Python 3.13 ; poids publics, sans authentification HF |

`partitura` est installé dans le venv mais n'est pas utilisé au final : DuET fait déjà les corrections
qu'on aurait demandées à partitura.

## 6. Licences des briques utilisées

| Brique | Rôle | Licence code | Poids / données | Conséquence |
|---|---|---|---|---|
| yt-dlp, yt-dlp-ejs | Téléchargement | Unlicense (EJS : Unlicense / MIT / ISC) | — | Les CGU de YouTube interdisent le téléchargement |
| Deno (paquet PyPI `deno`) | Runtime JS pour yt-dlp | MIT | — | OK |
| FFmpeg 6.1.1 (Ubuntu) | Décodage | Build `--enable-gpl` → GPL (LGPL si build adapté) | — | Appel en processus externe, pas de liaison |
| Transkun 2.0.1 | Audio → MIDI | MIT | Poids dans la wheel, entraînés sur MAESTRO (CC BY-NC-SA) | Zone grise pour un usage commercial |
| PyTorch | Inférence | BSD-3 | — | OK |
| **DuET** | MIDI → partition | MIT | **CC BY-NC 4.0** ; entraîné sur ASAP (NC-SA) et Gangqinpu | **Usage commercial interdit** sans accord des auteurs ; attribution obligatoire |
| music21 | Repli | BSD-3 | — | OK |
| pretty_midi | Lecture MIDI (repli) | MIT | — | OK |
| Verovio 6.4.1 | Gravure SVG | LGPL-3.0 ; police Leipzig sous SIL OFL | — | OK en bibliothèque |
| cairosvg 2.9 | SVG → PDF/PNG | LGPL-3.0 | — | OK |
| pypdf, fontTools, brotli | Fusion PDF, police | BSD-3, MIT, MIT | — | OK |
| Beat This! 1.1.0 (paquet PyPI `beat-this`) | Temps / premiers temps (§10) | MIT | Checkpoint `final0` (cloud.cp.jku.at), licence non précisée à part ; entraîné sur des jeux de données de licences diverses | À vérifier avant usage commercial |
| Enregistrements de test | — | Ilić op. 28/4 : CC BY 3.0 (Wikimedia Commons) ; Musopen op. 28/6 : CC0 (archive.org) | — | Œuvres du domaine public |

## 7. Gravure : règles appliquées et mesures avant / après

### 7.1 Règles

Elles sont appliquées après DuET et avant Verovio, dans `polish.py`. Chacune se désactive avec
`--disable-rules <nom>`. Les règles marquées « DuET » sont des réglages du moteur de gravure de DuET : elles
agissent pendant la mise en notation, sans changer les notes jouées. Les autres modifient le MusicXML.

| Règle | Où | Ce qu'elle fait |
|---|---|---|
| `metadata` | XML + SVG | Titre, sous-titre, compositeur, arrangeur ou interprète (`--title`, `--subtitle`, `--composer`, `--arranger`). Si rien n'est fourni : titre et chaîne YouTube par **oEmbed** (sans téléchargement ; `--meta-url` pour une source locale), puis titre yt-dlp, puis nom de fichier **nettoyé** (hash et mots comme `videoplayback` retirés), enfin « Transcription pour piano ». Un nom de fichier brut n'est plus jamais affiché. Le titre est grossi et mis en gras, le sous-titre en italique ; le nom de partie « Piano » est masqué |
| pied de page | SVG | « Transcription automatique piano2score » à gauche et « page n / N » à droite sur chaque page ; l'en-tête « – n – » de Verovio est retiré |
| `ottava` | DuET | 8va main droite si la mélodie atteint sol 6 (4 lignes supplémentaires) au moins deux fois (défaut DuET : la♯ 6). 8vb main gauche dès 3 attaques graves dont 2 au sol 1 ou plus bas (défaut : 6 dont 4) |
| `clefs` | DuET | La clé de sol à la main gauche dans l'aigu est gérée par DuET. Pénalité de changement de clé portée de 6 à 8 (hystérésis, pour éviter les clés qui clignotent) |
| `tempo` | DuET + XML | Nouvelle marque seulement si le tempo change de 15 % pendant 8 mesures (défaut : 8 % pendant 4). *rit.* seulement pour un ralenti marqué (ratio 0,85) d'au moins 3 mesures. Valeurs arrondies au métronome usuel (…, 56, 58, 60, 63, 66, 69, 72…). Une marque égale à la précédente après arrondi est retirée (la lecture MIDI est conservée) |
| `dynamics` | DuET + XML | Une nuance au plus par bloc de 16 mesures (défaut 8). Une nuance identique à la précédente est retirée |
| `rhythm` | DuET | Triolets et sextolets seulement s'ils expliquent nettement mieux le jeu (`duple_bias` 0,02 → 0,04). Aucune liaison interne à un temps n'a été trouvée dans les sorties DuET : pas de fusion à faire |
| `pedal` | XML | Marques de pédale retirées de l'affichage (elles restent dans les MIDI). DuET écrit la pédale jouée, une « change » presque à chaque demi-mesure : 64 marques pour les 25 mesures de Chopin. Verovio n'en dessine que le premier crochet et ignore les autres avec un avertissement |
| `breaks` | XML + Verovio | Nombre de mesures par système fixe pour chaque pièce, choisi selon la densité médiane (instants d'attaque par mesure, budget d'environ 50), réduit localement pour une mesure très dense ; pas de dernier système d'une seule mesure. A4, `scale` 40, justification verticale, numéro de mesure en début de système (Verovio), police Leipzig |

### 7.2 Mesures (`python -m piano2score.metrics`)

Les « avant » sont les sorties de la version précédente (DuET avec ses réglages par défaut). Pour le medley,
la colonne « chapitres sans règles » isole l'effet du découpage (`--disable-rules
ottava,clefs,tempo,dynamics,rhythm,pedal,breaks`). Les deux dernières colonnes portent sur le même découpage
et les mêmes notes.

| Indicateur | Chopin avant | Chopin après | Medley avant (d'un bloc) | Medley, chapitres sans règles | Medley, chapitres + règles |
|---|---|---|---|---|---|
| Mesures | 26 | 26 | 229 | 193 | 193 |
| Notes écrites (têtes, liaisons comprises) | 601 | 601 | 2743 | 2596 | 2596 |
| Lignes supplémentaires max | 4 | 4 | 5 | 5 | 5 |
| Notes à ≥ 4 lignes supplémentaires | 2 | 2 | 26 | 25 | **15** |
| Lignes 8va/8vb | 0 | 0 | 4 | 4 | **8** |
| Marques de tempo | 1 | 1 | 18 | 14 | **10** (1 par morceau, 3 dans le dernier) |
| Nuances | 1 | 1 | 15 | 15 | **13** |
| Marques de pédale affichées | 64 | **0** | 222 | 226 | **0** |
| Liaisons de prolongation | 2 | 2 | 370 | 199 | 199 |
| dont internes à un temps | 0 | 0 | 0 | 0 | 0 |
| N-olets | 2 | 2 | 4 | 4 | 4 |
| Changements de clé | 0 | 0 | 2 | 2 | 2 |
| Notes ≤ triple croche | 4 | 4 | 0 | 0 | 0 |
| Systèmes / pages | 7 / 2 | 5 / **1** | auto / 9 | auto / 13 avec sommaire | 40 / 13 avec sommaire |

Lecture :
- **Justesse inchangée.** Les notes et le rythme de Chopin sont identiques avant et après. Pour le medley, les
  colonnes « sans règles » et « + règles » ont les mêmes notes.
- **Le découpage en chapitres est le plus gros gain** : −16 % de mesures et −46 % de liaisons. Chaque morceau
  reçoit sa propre mesure : le thème principal de ME1 en 3/4 et en do majeur, *Suicide Mission* en 6/4 et en
  fa majeur, les autres en 4/4 et en mi mineur / sol majeur. D'un bloc, DuET imposait un 3/4 à 106 mesures et
  des syncopes liées pour compenser.
- **Registre** : −40 % de notes à 4 lignes supplémentaires ou plus (25 → 15) grâce à 4 lignes 8va/8vb de plus.
  Il reste le cas de *Leaving Earth* : la main droite alterne do 4 et si 6 dans une même figure, un 8va ne
  peut donc pas s'appliquer. La seule écriture propre serait de passer une partie des notes à l'autre portée.
- **Tempo** : 18 → 10 marques, soit une par morceau, plus 2 vrais changements de section dans le dernier.
- Chopin tient désormais sur **une page** (5 mesures par système) au lieu de deux.
- Défauts que les règles ne traitent pas : levée de Chopin (si pointé + croche/double croche), mesures 12 et
  16–18 ornées, mi♭/ré♯ hésitants dans les accords chromatiques. Ils dépendent du modèle, pas de la gravure,
  et `review.json` les signale.

Exemples : `docs/exemples/chopin-op28-4-avant.pdf` / `-avant-page1.png` (version précédente) et
`docs/exemples/chopin-op28-4-apres.pdf` / `-apres-page1.png`. Le medley (œuvre protégée) reste dans
`out/mass_effect_medley_v2/` et n'est pas versionné.

## 8. Chapitrage

**Entrée** : `--chapters fichier.txt`, une ligne `m:ss Titre - Compositeur` par morceau. Pour une URL YouTube,
la chaîne lit aussi les chapitres de la vidéo (`chapters` de yt-dlp, ou horodatages de la description). Ici,
cette lecture échoue à cause du même blocage anti-robot ; l'échec est noté dans `run.json` et n'est pas fatal.

**Méthode** : pas de nouvelle transcription audio. Le `performance.mid` est découpé :
1. **Recalage de chaque coupe** dans ±2 s autour de l'instant annoncé. On choisit l'attaque qui suit le plus
   long creux, avec le moins de notes encore tenues. La coupe se place 50 ms avant cette attaque.
2. **Notes tenues** : une note qui traverse la coupe reste entière dans le morceau précédent ; aucune note
   n'est coupée. L'état de la pédale au moment de la coupe est recopié au début du morceau suivant.
3. **DuET tourne sur chaque morceau séparément** : tonalité, mesure, tempo propres, et numérotation à partir
   de la mesure 1. Puis règles de gravure et rendu par morceau.
4. **Sorties** : `chapters/NN-titre.pdf`, `.musicxml`, `-page1.png`, `.performance.mid`, `duet-NN/`.
   `score.pdf` réunit une page de titre et sommaire (titres, compositeurs, numéros de page), puis chaque
   morceau sur une nouvelle page avec son titre (sous-titre « Medley (n/N) », compositeur, arrangeur) et une
   pagination continue. `score.musicxml` est la concaténation des morceaux (saut de page, titre en tête de
   chaque morceau, mesures renumérotées) pour MuseScore ou le banc d'essai.
5. **Doutes** : une coupe sans creux (< 0,25 s), ou avec plus de 2 notes tenues sans creux d'au moins 1 s,
   ajoute un point `chapter-cut` dans `review.json`. Les points de DuET y portent le numéro de chapitre.

**Medley Mass Effect** (fichier envoyé `5c1da539-videoplayback.mp4`, 8:45, MIDI v1 réutilisé) :
- oEmbed de `https://www.youtube.com/watch?v=AScCvpYZFak` : titre « Mass Effect: The Ultimate Piano Tribute
  (Farewell BioWare) », chaîne **AtinPiano**. Choix d'affichage : titre « Mass Effect Medley », ce titre exact
  en sous-titre, « Arr. AtinPiano ».
- **Pas de décalage audio / vidéo.** Les plus longs creux d'attaques du MIDI tombent sur les instants annoncés :
  84,8 s (annoncé 1:24), 168,3 s (2:48), 231,3 s (3:51), 349,6 s (5:49), avec des silences de 1,7 à 3,4 s.
  Les recalages vont de −0,19 s à +0,78 s. Les 2:56 restantes après 5:49 forment simplement le dernier morceau
  (*An End, Once And For All*, 57 mesures, 3 pages) ; le jeu se termine à 8:36. Aucun recalage global n'a été
  appliqué.
- Coupes les plus serrées : 1:58 (creux 0,72 s, 2 notes tenues) et 2:18 (creux 0,31 s), enchaînements sans
  pause. 2:48 a 3 notes tenues par la pédale, mais un creux de 2,1 s.

| N° | Morceau | Coupe (s) | Mesures | Mesure, armure | ♩ | Pages |
|---|---|---|---|---|---|---|
| 1 | Leaving Earth | 0,0 | 22 | 4/4, 1♯ | 69 | 1 |
| 2 | Reflections | 84,8 | 11 | 4/4, 1♯ | 76 | 1 |
| 3 | A Future For The Krogan | 118,5 | 8 | 4/4, 1♯ | 92 | 1 |
| 4 | Reignite | 137,9 | 13 | 4/4, 1♯ | 96 | 1 |
| 5 | I Was Lost Without You | 168,3 | 21 | 4/4, 1♯ | 66 | 1 |
| 6 | Mass Effect Main Theme | 231,3 | 34 | 3/4, — | 132 | 2 |
| 7 | Suicide Mission | 277,8 | 27 | 6/4, 1♭ | 152 | 2 |
| 8 | An End, Once And For All | 349,6 | 57 | 4/4, 1♯ | 92 | 3 |

Temps (`--midi`, sans transcription) : DuET + gravure de 8 morceaux = 183 s + 11 s, soit 194 s pour 8:36 de jeu
(RTF 0,38), sur une machine peu chargée. Le jeu d'un seul tenant prenait 173 s + 4 s. Les tempos du tableau
sont ceux de DuET (♩) ; l'affichage les arrondit (68 → 69, 78 → 76, 94 → 92, 97 → 96, 130 → 132, 91 → 92).

## 9. Suites proposées

1. Brancher `review.json` sur une interface de relecture (DuET fournit déjà les modifications candidates).
2. Ingestion YouTube : worker isolé avec cookies ou plugin PO token (bgutil), ou n'accepter que l'envoi de fichier.
3. Gravure : répartir entre les deux portées les figures qui alternent grave et suraigu, forcer l'accord final
   tenu, harmoniser l'orthographe des accords chromatiques sur toute la mesure, proposer une pédale simplifiée
   (« Ped. / * » par phrase) plutôt que de la masquer.
4. Tester des pièces rapides et de la pop (point fort annoncé de DuET), puis comparer avec Rubato via le banc
   d'essai (`bench/`).
5. Licences : contacter les auteurs de DuET pour les poids, ou prévoir un réentraînement sur données libres
   avant tout usage commercial.
6. Mesure : traiter le 3/4 lu en 4/4 (contraindre le chiffrage de DuET, ou réentraîner avec des temps externes), les
   changements de mesure (Liszt 6/8 → 9/8) et un vrai suivi de temps sur MIDI ; armure : décider à l'échelle de la
   pièce entière (armure de l'édition pour Schubert), réorthographier les passages modulants sans changement d'armure.

## 10. Mesure et armure : Beat This! et règles d'armure (v2)

Défauts visés (banc B v1, `bench/results/rapport.md` §4) : mesures doublées ou chiffrage faux sur 5 extraits sur 12,
sans aucun signalement ; armure enharmonique fausse ou modulations passagères écrites avec une nouvelle armure.
Résultats complets : `bench/results/rapport-v2.md`, `bench/results/avant_apres_v2.md`.

### 10.1 Mesure (règle `meter`, `beats.py`, `meter.py`)

- **DuET n'accepte pas de temps externes** (vérifié dans `third_party/DuET` : le modèle prédit mesure et position de
  chaque note ; les « frames » de temps sont les siennes). On agit donc autour de lui.
- **Beat This!** (`beat-this` 1.1.0, MIT, checkpoint `final0`) estime temps et premiers temps sur `audio.wav` →
  `beats.json`. Avec `--midi` et une source audio/vidéo, la source est décodée pour cela (elle doit être
  l'enregistrement dont vient le MIDI) ; avec chapitres, les temps sont découpés par morceau.
- **Contrôle** : chaque intervalle entre deux temps entendus est converti en noires de la partition DuET (via les
  notes) ; rapport r = noires par temps / unité de temps du chiffrage (noire, noire pointée en 6/8…).
- **Correction** : si r s'écarte de plus de ×1,35 (et que les temps audio sont réguliers), DuET est relancé sur le
  MIDI étiré d'un facteur 1/r (`duet/stretch/`), puis les tempos écrits sont remis à l'échelle. Ce second passage
  n'est gardé que s'il s'accorde mieux avec Beat This!. Ensuite, si Beat This! compte 2 temps par mesure là où DuET
  écrit 4/4 (ou 4 pour 2/4), les barres sont regroupées : 2/4 si la noire est plus rapide que 84, sinon 4/4.
- **Signalements** `kind: meter` dans review.json : correction appliquée (haute), 2/4 ou 4/4 (moyenne), désaccord de
  pulsation ou de chiffrage non corrigé (haute si les temps sont fiables, basse sinon), durée de mesure inhabituelle.
- **Sans audio**, Beat This! tourne sur un rendu synthétique du MIDI ; mesuré peu fiable, il ne sert qu'aux
  signalements (priorité basse).

### 10.2 Armure (règles `modulation` et `enharmonic`, `keys.py`)

Appliquées au choix d'armure de DuET (`keyfit.propose`, encapsulé), si bien que DuET réorthographie ensuite les notes
dans l'armure retenue (spellfit) :
- `modulation` : une nouvelle armure n'est gardée que si elle dure ≥ 8 mesures (16 pour une tonalité voisine à une
  quinte) et économise ≥ 2,5 altérations affichées par mesure ; une armure d'ouverture qui ne se justifie pas face à
  la suivante est remplacée (ouverture chromatique de la Polonaise op. 53).
- `enharmonic` : jamais 7 altérations quand l'équivalent en a 5 ; entre ±6, fa♯ majeur / mi♭ mineur selon le mode.
  La♭ mineur écrit à 4 bémols (Schubert D899/4) n'est pas un cas d'enharmonie et n'est pas traité.

Chaque règle se désactive : `--disable-rules meter,modulation,enharmonic`.

### 10.3 Effet mesuré (banc B, audio, même MIDI de jeu ; avant = commit 8f1d586)

| | Avant | Après |
|---|---|---|
| OMR-NED ↓ / MV2H ↑ | 0,541 / 0,862 | **0,418 / 0,900** |
| Chiffrage / armure / nb de mesures justes | 10 / 8 / 8 sur 12 | **11 / 11 / 10** sur 12 |
| Bach BWV 858 : mesures, armure, OMR-NED | 14, −6, 0,811 | **7, +6, 0,211** |
| Beethoven op. 14/2 : chiffrage, OMR-NED | 4/4, 0,883 | **2/4, 0,402** |
| Rachmaninov op. 23/6 : mesures, OMR-NED | 19, 0,869 | **9, 0,693** |
| Polonaise op. 53 : armure, OMR-NED | +5 puis −4, 0,382 | **−4, 0,151** |

Chaque règle améliore la moyenne (ablation). Régressions : Schumann (armure juste mais orthographe des notes
modulantes moins proche de l'édition, OMR-NED +0,014) et Bach BWV 858 depuis le MIDI seul (+0,024). Non corrigés :
Beethoven op. 10/1 (3/4 lu en 4/4, désormais signalé), Liszt (6/8 → 9/8), Schubert (armure de l'édition).
Notes inchangées (F1 identique). Chopin op. 28 n° 4 : MusicXML identique ; medley Mass Effect (`out/mass_effect_medley_v3/`) :
seul *I Was Lost Without You* change (21 → 16 mesures, valeurs cohérentes avec la durée jouée).

**Coût** : Beat This! 4 à 7 s par fichier (RTF 0,05–0,07 sur 2 fils, 0,04 sur 4 fils), ≈ 80 Mo ; second passage
DuET seulement en cas de désaccord (+5 à 8 s pour 30 s d'audio). Medley : 217,6 s contre 194,5 s.

## 11. Analyse globale de la mesure et de l'armure (option `--global-analysis`, v3, expérimentale)

Défauts visés (rapport v2 §4, défauts n° 1 et 3) : DuET décide mesure et armure dans des fenêtres de 32 s,
et les règles v2 ne voient la pièce qu'à travers sa sortie. Beethoven op. 10/1 (3/4 lu en 4/4), Liszt S145/2
(34 mesures au lieu de 29, changement 6/8 → 9/8 perdu) et Schubert D899/4 (la♭ mineur écrit avec l'armure de
la♭ majeur dans l'édition) restaient faux. Code : `src/piano2score/globalan.py`, branché dans `score.py`.
**Désactivé par défaut** : `p2s … --global-analysis` ou `pipeline.run(…, global_analysis=True)` ; sans
l'option, la sortie est identique à la v2 (vérifié sur les 12 extraits du banc B). Avec des chapitres,
l'analyse porte sur chaque morceau. Résultats : `bench/results/rapport-v3.md`.

### 11.1 Mesure

1. **Preuves sur toute la pièce, indépendantes de DuET** : temps et premiers temps Beat This! (audio entier) et,
   pour chaque temps entendu, une saillance tirée du MIDI de jeu (somme des vélocités attaquées, note grave,
   notes longues, changement harmonique entre temps voisins), centrée-réduite sur la pièce.
2. **Hypothèses** : regroupement des temps par N = 2, 3 ou 4, plus une hypothèse « par sections » (2 ↔ 3,
   pénalité de changement). Chaque hypothèse est mise en mesure par programmation dynamique sur tous les temps
   du morceau : une mesure contient N temps (N ± 1 toléré, pénalisé), sa durée par temps reste proche de celle de
   la mesure précédente, chaque premier temps est récompensé s'il coïncide avec un premier temps Beat This! et
   s'il est accentué. Les facteurs de pulsation ×0,5 / ×2 restent traités par la règle `meter` v2 ; ×1,5 est
   couvert par l'étirement calculé sur les mesures de l'hypothèse (Beethoven op. 10/1 : ×1,50).
3. **Deux notes par suite de barres** (hypothèse, ou barres réellement gravées par DuET ramenées en secondes) :
   F = accord (F1) avec les premiers temps Beat This!, C = contraste d'accent (saillance moyenne sur les barres
   moins ailleurs). **On ne contredit DuET que si l'hypothèse le bat sur les deux** (F +0,15, C ≥ 0, somme ≥ 0,5),
   si les temps sont réguliers, **et seulement pour passer d'un binaire écrit à un ternaire** (3/4 lu en 4/4 ;
   9/8 lu en 6/8). Sur les œuvres propres, les regroupements par 2 de Beat This! se sont révélés trop souvent
   faux pour décider 2/4 ↔ 4/4 ou ternaire → binaire (laissé à la règle v2).
4. **Action : décodage contraint de DuET**. DuET est relancé (`duet/global/`) sur le MIDI étiré pour que la
   mesure entendue dure une mesure écrite ; à chaque note, le chiffrage et la longueur de mesure sont imposés
   (seule la 1re mesure peut être une levée) et le numéro de mesure est ancré sur les barres de l'hypothèse
   (la note peut basculer dans la mesure suivante si elle précède une barre de moins de 0,12 s). Le résultat
   n'est gardé que si la part d'attaques sur la grille ne baisse pas de plus de 10 points et si ses barres
   s'accordent au moins autant avec Beat This!.
5. **Changements de mesure entre chiffrages composés** : quand DuET prédit 6/8 puis 9/8, sa gravure lisible
   unifie tout au chiffrage le plus fréquent (`duet/readable/meter.py`, branche « compound ») ; si ses barres
   d'origine s'accordent mieux avec Beat This! (F +0,15, C au plus −0,4), on regrave en gardant les changements.
6. **review.json** : point `meter:global-1` avec les notes F et C des barres actuelles et de chaque hypothèse, et la
   marge de décision (haute priorité si DuET a été relancé, moyenne si des changements ont été gardés, basse si
   une autre mesure est plausible sans marge suffisante). Détail dans `run.json`
   (`steps.score.global_analysis.meter`).

### 11.2 Armure

Règle qui encadre `modulation` et `enharmonic`, sur les armures par mesure choisies pour toute la pièce
(`keyfit.propose` encapsulé, DuET réorthographie ensuite les notes). Ordre :
1. référence provisoire = armure majoritaire du **choix brut de DuET** ;
2. règles v2, mais `modulation` ne remplace jamais une région durable (≥ 16 mesures) écrite dans cette
   référence (paramètre `protect` de `keys.stabilize`), sauf si elle est voisine d'une quinte de l'armure
   d'ouverture (passage à la dominante que la v2 retire à dessein : dans op. 14/2, DuET écrit ré majeur sur 47
   mesures sur 63). Sans cette protection, sur Schubert D899/4 entier, `modulation` remplaçait la♭ majeur
   (mesures 29-103) par sol♯ mineur puis toute la pièce passait en +3 ;
3. référence finale = armure majoritaire après les règles v2, puis les trois corrections ci-dessous.
   (Prendre la référence finale sur le choix brut dégradait 3 extraits de 30 s sur 12 : DuET y écrit
   brièvement −3 au lieu de −4, −6 au lieu de +6, +5 au lieu de −4, ce que la v2 corrige déjà.)

- **armure de référence** : celle qui couvre le plus de mesures (débuts et fins comptés double) ; le **mode**
  (majeur ou mineur relatif) est décidé par corrélation avec les profils de Krumhansl-Kessler et de Temperley
  (Kostka-Payne) sur l'histogramme des hauteurs de toute la pièce. Une première version prenait directement la
  tonalité des profils : elle s'est trompée d'armure sur 3 extraits sur 12 (BWV 862, op. 53, op. 14/2) ;
- **mineur homonyme** : une région dont les notes donnent (à 0,05 de corrélation près) le mineur de la tonique
  d'une pièce en majeur, et qui couvre moins de la moitié de la pièce, prend l'armure du majeur (Schubert D899/4) ;
- **enharmonie vers la référence** (±6 altérations au plus) ; **région non justifiée** : une région (autre
  qu'une simple variante enharmonique) dont les notes ne corrèlent pas mieux (+0,05) avec sa propre armure
  qu'avec la référence reprend la référence.

### 11.3 Effet mesuré et recommandation

Détail : `bench/results/rapport-v3.md` et `bench/results/global_avant_apres.md` (`bench/global_eval.py`).
- **Œuvres propres** (10 extraits de 64-120 s du test de DuET) : aucune action, sorties identiques
  (OMR-NED 0,599, chiffrage 6/10, armure 7/10 dans les deux cas).
- **Œuvres vues** : op. 10/1 relancé en 3/4 (30 s : OMR-NED 0,795 → 0,596 ; 100 s : 0,689 → 0,483, 106 mesures
  pour 104) ; S145/2 30 s : 34 → 29 mesures, OMR-NED 0,564 → 0,394 ; D899/4 entier : accord d'armure 0,27 → 0,68.
  B30 : OMR-NED 0,418 → 0,387, mesures ±10 % 10 → 12/12.
- **Audio dégradé** (banc C1) : pas de stabilisation de la mesure (aucune décision prise).
- Surcoût : 0-4 s, plus la relance de DuET quand elle est décidée (12 s pour 30 s d'audio, 47 s pour 100 s).
- **Recommandation : laisser l'option désactivée par défaut** (gains seulement sur des œuvres vues par DuET et
  Beat This!, seuils calés sur elles). Candidat plus prometteur pour l'armure : la configuration des auteurs de
  DuET (`key_switch=20`, `key_model_cost=0,025`), 7 → 9/10 armures justes sur les œuvres propres mais 11 → 10/12
  sur B30 ; à confirmer. Suites : Explore This! et MusicTimeA2S (mesure), PSE (orthographe et armure).

## 12. Décision de mesure robuste et phase du premier temps (option `--meter-robust`, v4, expérimentale)

Défaut visé (banc C, `bench/results/rapport-C.md` §5 n° 1) : la règle `meter` v2 bascule d'un bloc sous audio
dégradé (BWV 858 : +0,6 d'OMR-NED dans 7 conditions sur 11) et la phase de la barre n'est pas contrôlée
(*Doctor Gradus* : 90 % de notes justes, OMR-NED 0,90). Code : `src/piano2score/meter_robust.py`, branché par
`score._meter_pass_robust` à la place de `_meter_pass`. **Activé par défaut depuis le 14/12/2026** (décision produit : cible = enregistrements réels) ; `p2s … --no-meter-robust` ou
`pipeline.run(…, meter_robust=False)` redonne la sortie v3. Résultats :
`bench/results/rapport-v4.md`.

### 12.1 Diagnostic

- La bascule n'est **pas une marge proche d'un seuil** : sur BWV 858, DuET écrit toujours la croche jouée en
  noire ; Beat This! donne un temps de 1,04 s (r = 2,0 → correction) ou de 0,52 s (r = 1,0 → rien) selon la
  condition, avec une régularité de 0,9-1,0 dans les deux cas. C'est un saut de niveau métrique du suiveur ;
  seuil, marge ou hystérésis sur r n'y changent rien.
- Un second suiveur, **Explore This!** (même équipe, grille de tatums → temps → mesure, MIT), se trompe
  à peu près aussi souvent mais **pas sur les mêmes cas** (BWV 858 : bon niveau dans 6 conditions sur 9 contre
  5 sur 12 pour Beat This!). Sur le rendu synthétique du MIDI transcrit, les deux suiveurs sont stables mais au
  niveau de la croche : le niveau noté ne se lit pas dans les notes seules.
- *Doctor Gradus* : niveau et nombre de mesures justes, mais DuET a perdu une croche au début : toutes les
  barres ont une croche de retard.

### 12.2 Méthode

1. `beats.json` contient en plus `explore_this` (poids `final0`, décodage de Viterbi, transition 0,3 comme
   l'article ; ≈ 1,9 s pour 30 s d'audio sur 2 fils ; téléchargés au premier appel, empreinte vérifiée).
2. **Niveau** : chaque suiveur fiable (≥ 8 temps, régularité ≥ 0,6) vote « garder » (r à ×1,35 de 1) ou
   « étirer ×1/r », poids = régularité. Étirement si poids(étirer) − poids(garder) ≥ 0,5 et propositions
   concordantes (±20 %) ; facteur ramené au rapport simple le plus proche (1/3, 1/2, 2/3, 3/2, 2, 3) à ±6 %.
   Le second passage DuET n'est gardé que s'il s'accorde mieux avec les suiveurs qui ont voté. En cas de
   désaccord : partition de DuET gardée, point `meter` haute priorité avec l'étirement proposé.
3. **Regroupement 2/4 ↔ 4/4** (règle v2 par suiveur) : appliqué si un suiveur le demande et qu'aucun suiveur
   fiable dont les mesures s'accordent déjà avec DuET (±10 %) ne s'y oppose.
4. **Phase** (mesure constante sur ≥ 90 % des mesures, ≥ 6 mesures) : pour chaque décalage g des barres à la
   croche près, F = accord (F-mesure à 0,1 s) des barres avec les premiers temps de chaque suiveur (moyenne),
   S = accent moyen des positions de barre (z-scores : note la plus grave, nombre d'attaques, durée la plus
   longue, vélocité), relatif à la moyenne des décalages. Les barres sont déplacées (1re mesure en levée de
   g noires, notes inchangées, regravure DuET) si F gagne ≥ 0,25 sans perte d'accent, ou si l'accent gagne
   ≥ 1 écart-type sans perte de F ; sans premiers temps entendus, jamais. Idée reprise de MusicTimeA2S
   (phase dans la mesure), dont le modèle n'est pas intégré (poids CC BY-NC-SA, mamba-ssm CUDA).
5. `run.json` (`steps.score.meter.robust`) : votes, marges, notes de chaque décalage, temps des barres ;
   `review.json` : points `meter:robust-*`.

### 12.3 Effet mesuré et recommandation

Mêmes entrées, avant = chaîne par défaut (`bench/meter_v4.py`) :

| Groupe | n | OMR-NED ↓ | MV2H ↑ | Mesures ±10 % |
|---|---|---|---|---|
| Œuvres non vues par DuET | 14 | 0,592 → 0,591 | 0,836 → 0,840 | 9 → 9 |
| C1 (smartphone fort, grande salle, piano droit, codec 128) | 24 | 0,697 → 0,639 | 0,832 → 0,848 | 10 → 12 |
| C2 (enregistrements réels) | 8 | 0,513 → 0,432 | 0,845 → 0,855 | 4 → 5 |
| B vu (contrôle) | 11 | 0,419 → 0,389 | 0,901 → 0,905 | 9 → 9 |

Gains : *Doctor Gradus* 0,900 → 0,512 (phase), Nocturne B108 0,508 → 0,242 (regroupement), BWV 858 piano
droit 0,836 → 0,210 et op. 14/2 grande salle 0,877 → 0,473 (vote). Une régression (op. 14/2 piano droit,
phase, +0,10). BWV 858 reste faux sous smartphone fort et grande salle (les deux suiveurs prennent la croche).
**Option gardée désactivée** : aucun gain sur les œuvres non vues en audio propre ; recommandée pour les
prises réelles ou dégradées. Le pas de phase (croche) a été choisi après avoir vu *Doctor Gradus*.

## 13. Orthographe des altérations et armure : PSE réimplémenté (règle `spelling`, v5)

Code : `src/piano2score/spelling.py` ; résultats : `bench/results/rapport-v5.md`.

### 13.1 Méthode

DuET écrit des dièses « canoniques » puis épelle chaque note dans l'armure retenue ; l'orthographe des
passages chromatiques et des modulations en souffre. PSE (Bouquillard et Jacquemard, arXiv:2402.10247,
2606.20198) choisit le nom des notes comme un graveur : le moins d'altérations écrites. Le code des auteurs
n'étant pas public (licence invérifiable), l'algorithme publié est réimplémenté :
1. pour chaque mesure et chacune des 30 tonalités (armure −7..+7, majeur / mineur harmonique), meilleure
   orthographe par recherche en faisceau ; état = altération en cours par portée, nom de note et octave ;
   coût lexicographique : altérations écrites, notes hors de la gamme orthographiée, doubles altérations et
   do♭/fa♭/mi♯/si♯ hors gamme, distance sur la ligne des quintes ;
2. tonalités locales par Viterbi (coût de modulation 2 par quinte, enharmonie comprise) ; armure globale
   parmi les tonalités à 5 % du minimum d'altérations, la plus proche des tonalités locales ;
3. seconde passe : chaque mesure est ré-épelée dans l'armure retenue, le « hors gamme » pris dans la
   tonalité locale ; les `<accidental>` sont recalculés ; une note liée garde l'orthographe de sa source.

Post-traitement du MusicXML de DuET, avant les retouches de `polish` : hauteurs MIDI, liaisons, accords,
voix, portées et durées inchangés. Par défaut (règle `spelling`), **seules les notes** sont ré-épelées et
l'armure de DuET (règles `modulation`, `enharmonic`) est gardée ; `--pse-key` remplace l'armure principale
par l'armure globale PSE (jamais 7 altérations : règle `enharmonic`). `--key-authors` applique le réglage
d'armure des auteurs de DuET (`key_switch=20`, `key_model_cost=0,025`). Coût : < 2 s par extrait.

### 13.2 Effet mesuré et recommandation

| Groupe | Erreurs d'orthographe base → `spelling` | Notes altérées justes | Armure base / `--pse-key` / `--key-authors` | OMR-NED, MV2H |
|---|---|---|---|---|
| Non vues (14) | 113 → 57 | 94,0 → 96,9 % | 11 / 10 / 13 sur 14 | inchangés (`--key-authors` : MV2H 0,840 → 0,861) |
| C2 réels (8) | 52 → 53 | 90,6 → 90,3 % | 7 / 8 / 7 sur 8 | inchangés (`--pse-key` : OMR-NED 0,432 → 0,403) |
| B vu (11) | 280 → 292 | 80,7 → 80,3 % | 10 / 8 / 9 sur 11 | inchangés |

Armures à 5-7 altérations (6 extraits) : 77 → 55 erreurs. La règle `spelling` est **active par défaut**
(`--disable-rules spelling` pour revenir à l'orthographe de DuET). L'armure PSE glisse d'une quinte quand
l'extrait module : elle reste une option. Le réglage des auteurs de DuET, combiné à `spelling`, est la
meilleure variante sur les œuvres non vues (13/14 armures, 99,1 % d'orthographe) mais perd BWV 862 (vue) :
option, à réévaluer sur un banc plus large. Deux ajustements ont été faits après avoir vu des pièces du banc
(rapport v5 §3) ; les paramètres de l'algorithme n'ont pas été réglés.
