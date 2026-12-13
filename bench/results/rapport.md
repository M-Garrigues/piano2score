# Rapport du banc d'essai qualité — piano2score (12/12/2026)

Version évaluée de la chaîne : `p2s` du commit `cfb4bef` (Transkun V2 → DuET → Verovio), CPU, `--backend auto`
(DuET a été utilisé sur toutes les exécutions). Référence : Rubato v1.0.1 (AGPL, checkpoint FP32 816 Mo), CPU, 2 fils.
Base naïve : import MIDI quantifié de music21 (ce que fait un éditeur sans modèle), sur le MIDI de référence.
Tableaux complets et détail par extrait : `tableaux.md`, `bench_A.csv`, `bench_B.csv`, `bench_D.csv`.
Pour rejouer : `bench/README.md` (`.venv-bench/bin/python bench/run.py all`).

## 1. Résumé

| Critère | Notre chaîne (p2s) | Rubato | Seuil indicatif | Verdict |
|---|---|---|---|---|
| A. F1 attaques (MAESTRO test, 10 × 60 s) | **0,986** | 0,971 | ≥ 0,95 | atteint |
| A. F1 attaque + fin | **0,927** | 0,829 | ≥ 0,80 | atteint |
| A. F1 attaque + fin + vélocité | **0,922** | 0,788 | – | |
| B. OMR-NED moyen, audio → partition (12 extraits, ↓) | 0,550 (médiane 0,539) | **0,513** (médiane 0,582) | faire mieux que la base naïve (0,959) | atteint ; à égalité avec Rubato |
| B. MV2H moyen (11 extraits, ↑) | **0,862** | 0,805 | idem (naïf 0,455) | atteint |
| B. Chiffrage juste | **10/12** | 6/12 | ≥ 10/12 | atteint (juste) |
| B. Armure juste | 8/12 | 8/12 | ≥ 10/12 | **non atteint** |
| B. Vérifications de présentation réussies | **9,1/10** | 8,3/10 | – | |
| D. RTF bout en bout, CPU, à chaud (2 fils) | 1,08 | **0,53** | 5 min d'audio en < 5 min (RTF < 1) | **non atteint** (≈ 5 min 25 s pour 5 min) |
| D. Pic de mémoire | **1,4 Go** | 5,1–5,7 Go | – | |

En une phrase : **les notes sont juste (≥ seuil), la partition est au niveau de Rubato en moyenne mais l'erreur se
concentre sur deux défauts systématiques — le niveau métrique (mesures doublées ou chiffrage faux) et l'armure
(enharmonie ou modulations fantômes) — et la vitesse CPU est légèrement au-dessus de la cible.**

## 2. Banc A — transcription des notes

MAESTRO v3, split test, 60 premières secondes de 10 pièces (un compositeur par pièce : Chopin, Beethoven, Schubert,
Liszt, Bach, Scarlatti, Rachmaninov, Debussy, Mozart, Haydn), WAV extraits du zip distant par HTTP Range.
`mir_eval` 0.8.2, tolérances standard, durées prolongées par la pédale des deux côtés.

| Système | Précision attaques | Rappel attaques | F1 attaques | F1 attaque+fin | F1 attaque+fin+vél. |
|---|---|---|---|---|---|
| p2s (Transkun V2) | 0,998 | 0,976 | **0,986** | **0,927** | **0,922** |
| Rubato (mode `midi`) | 0,987 | 0,956 | 0,971 | 0,829 | 0,788 |

- p2s gagne sur les 10 extraits pour les trois métriques. Pire extrait : Liszt, *Réminiscences de Don Juan*
  (F1 attaques 0,941, attaque+fin 0,878) ; le rappel (0,976) est le point faible, pas la précision (0,998) :
  ce sont des notes manquées dans les passages très denses, pas des notes inventées.
- Même constat sur les 12 extraits du banc B (30 s) : F1 attaques 0,990 (p2s) contre 0,966 (Rubato).
- Les chiffres sont cohérents avec la littérature (Transkun ≈ 98 F1 sur MAESTRO).

## 3. Banc B — partition

12 œuvres ASAP dont l'audio est dans le split test de MAESTRO (Bach BWV 862 prélude, BWV 858 fugue ; Beethoven
5-1, 10-1, 16-1 ; Chopin op. 10/12, op. 53 ; Debussy *Pour le piano* I ; Liszt S145/2 ; Rachmaninov op. 23/6 ;
Schubert D899/4 ; Schumann Toccata), une interprétation chacune. Extraits de ≈ 30 s (29,2–30,7 s) coupés juste avant
une barre de mesure grâce aux annotations ASAP (7 à 36 mesures selon l'œuvre) ; la partition de référence est recadrée
sur les mêmes mesures.

| Système | Niveau | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | multi-hauteur | voix | métrique | valeurs | harmonie | Vérifs /10 |
|---|---|---|---|---|---|---|---|---|---|---|
| p2s | audio (chaîne complète) | 0,550 | 0,523 | **0,862** | 0,942 | **0,885** | **0,719** | **0,951** | **0,815** | **9,1** |
| p2s | MIDI de référence (étape MIDI → partition seule) | 0,550 | 0,524 | 0,858 | 0,942 | 0,881 | 0,742 | 0,955 | 0,770 | 8,9 |
| Rubato | audio | **0,513** | **0,482** | 0,805 | **0,949** | 0,856 | 0,523 | 0,924 | 0,773 | 8,3 |
| naïf music21 | MIDI de référence | 0,959 | 0,953 | 0,455 | 0,810 | 0,374 | 0,085 | 0,790 | 0,214 | 2,8 |

MV2H : Liszt S145/2 exclu pour tous (alignement DTW de MV2H > 240 s) ; 5 extraits manquent aussi pour la base naïve.

**Lecture.**
1. **Niveau i ≈ niveau ii** : la chaîne complète et la chaîne nourrie du MIDI parfait donnent la même partition
   (OMR-NED 0,550 dans les deux cas). La transcription n'est plus le goulot ; **tout le gain à aller chercher est dans
   l'étape MIDI → partition (DuET + règles)**.
2. **p2s vs Rubato : match nul, profils différents.** p2s gagne 6 extraits sur 12 en OMR-NED, 7 sur 11 en MV2H. p2s
   a une meilleure métrique (chiffrage juste 10/12 contre 6/12 ; Rubato divise souvent les mesures en deux : Liszt en
   3/8 avec 67 mesures pour 29, Chopin op. 10/12 en 6/8) ; Rubato orthographie mieux les tonalités (Schubert
   D899/4 : OMR-NED 0,17 contre 0,85 pour p2s). Les deux font très bien sur les cas « faciles » (Bach BWV 862 :
   0,10–0,11 ; Schumann : 0,19–0,24).
3. **Énorme écart avec l'import MIDI naïf** (0,96 → 0,55) : la valeur ajoutée de DuET est réelle.
4. OMR-NED est très sensible à deux erreurs globales (mesure décalée, armure enharmonique) qui pénalisent chaque
   symbole : il faut le lire avec MV2H et les vérifications ci-dessous.

**Vérifications de présentation (part des extraits qui passent)** :

| Vérification | p2s audio | p2s MIDI réf. | Rubato | naïf |
|---|---|---|---|---|
| chiffrage juste | **0,83** | 0,83 | 0,50 | 0,25 |
| armure juste | 0,67 | 0,58 | 0,67 | 0,17 |
| nombre de mesures ±10 % | **0,67** | 0,67 | 0,25 | 0,17 |
| deux portées | 1,00 | 1,00 | 1,00 | 0,00 |
| pas d'excès de n-olets | 1,00 | 0,92 | 1,00 | 0,00 |
| pas d'excès de notes ≤ 1/32 | 1,00 | 1,00 | 1,00 | 1,00 |
| altérations cohérentes avec l'armure | 0,92 | 0,92 | 0,92 | 1,00 |
| notes dans une portée plausible | 1,00 | 1,00 | 1,00 | 0,00 |
| accords jouables (≤ 19 demi-tons/portée) | 1,00 | 1,00 | 1,00 | 0,08 |
| silences ≤ 2 × référence | 1,00 | 1,00 | 1,00 | 0,17 |

## 4. Top 5 des défauts de partition observés (p2s)

1. **Niveau métrique faux : mesures doublées ou fusionnées (5/12 extraits).**
   Bach fugue BWV 858 : 14 mesures au lieu de 7 (barre toutes les deux noires, valeurs doublées) ; Rachmaninov
   op. 23/6 : 19 mesures au lieu de 9 ; Beethoven op. 10/1 (5-1) : écrit en 4/4 au lieu de 3/4, 14 mesures au lieu
   de 28 depuis l'audio (19 depuis le MIDI) ; Beethoven op. 14/2 (10-1) : 4/4 au lieu de 2/4, avec une mesure
   parasite en 3/8 en m. 2 depuis l'audio ; Liszt S145/2 : 34 mesures au lieu de 29 et passage 6/8 → 9/8 (vers
   m. 14, 17,8 s) non détecté. Ces 5 extraits ont les pires OMR-NED (0,57–0,89). `review.json` ne signale pas ces
   erreurs (un seul signalement « duple » sur Beethoven 10-1).
2. **Armure enharmonique (3/12).** Bach BWV 858 en fa♯ majeur écrit en sol♭ majeur (−6 au lieu de +6) ;
   Schubert D899/4 (la♭ mineur/majeur, armure à 4 bémols dans l'édition) écrit avec 5 dièses ; Polonaise op. 53
   m. 1–8 avec 5 dièses avant de revenir à 4 bémols en m. 9. Effet mesuré : en réorthographiant simplement la sortie
   p2s dans l'armure de la référence, l'OMR-NED de Schubert passe de **0,85 à 0,40** et celui de la Polonaise de
   **0,40 à 0,26** (`whatif_armure.json`). Altérations « à contre-sens » : 31 % des notes de la Polonaise.
3. **Changements d'armure fantômes sur une modulation passagère (3/12).** Bach BWV 862 : passage à mi♭ majeur en
   m. 9–18 alors que l'édition garde 4 bémols ; Schumann Toccata : 3 bémols en m. 14–17 puis retour à do ;
   Beethoven op. 14/2 depuis le MIDI de référence : 2 dièses au lieu de 1. Ils sont signalés dans `review.json`
   (type `key`), mais appliqués d'office.
4. **Voix et répartition rythmique fragiles dans la polyphonie dense** : MV2H voix 0,885 ; sur Debussy, Beethoven
   op. 10/1 et op. 14/2, `review.json` signale 7 à 8 notes « déplacées » (`displaced`) par extrait ; la composante
   « valeurs » reste bonne (0,95), le problème est surtout l'attribution des notes aux voix et aux temps.
5. **Orthographe des altérations locale** : 2 à 11 signalements `spelling` par extrait (Liszt : 11 ; Schumann : 8 ;
   Debussy : 6), avec des notes d'agrément mal placées (Liszt : 4 `grace`). Moins grave que les points 1–3, mais très
   visible pour un pianiste.

À noter côté positif : aucune portée unique, aucun accord injouable, pas d'excès de n-olets ni de triples croches,
silences raisonnables : la partition « a l'air » d'une partition, contrairement à l'import naïf (34 accords injouables
et 41 % de notes en n-olets sur Bach BWV 862).

## 5. Banc D — vitesse et mémoire

Mesures « au calme » (machine sans autre charge, 4 CPU, `P2S_THREADS=2`, `P2S_DUET_THREADS=2`, Rubato 2 fils,
modèles en cache disque) : un extrait de 60 s (Bach) et une pièce entière de 156 s (Chopin op. 10/12).

| Système | Audio | Ingestion | Transcription | Partition | Gravure | Total | RTF | Pic RSS |
|---|---|---|---|---|---|---|---|---|
| p2s | 60 s | 0,2 s | 47,9 s | 15,0 s | 1,4 s | 64,6 s | 1,08 | 1,33 Go |
| p2s | 156 s | 1,7 s | 96,2 s | 67,0 s | 3,9 s | 169,1 s | 1,08 | 1,39 Go |
| Rubato (`score`) | 60 s | – | – | – | – | 30,2 s | 0,50 | 5,09 Go |
| Rubato (`score`) | 156 s | – | – | – | – | 87,3 s | 0,56 | 5,12 Go |

- Transcription Transkun : RTF ≈ 0,6–0,8 ; DuET : RTF ≈ 0,25–0,43 ; Verovio : négligeable (≈ 0,02).
- **Démarrage à froid** (premier lancement après redémarrage) : +51 s pour p2s sur l'extrait de 60 s
  (RTF 1,93) et +78 s pour Rubato ; le tout premier appel DuET de la session a pris 388 s (téléchargement/mise en
  cache initiale du modèle).
- Pendant les bancs A/B, la machine était partagée (Rubato et l'autre agent en parallèle) : RTF observés de 1,3 à 5,1,
  non représentatifs ; seuls les chiffres ci-dessus servent de référence.
- Extrapolation : 5 min d'audio ≈ 5 min 25 s sur 2 fils CPU, juste au-dessus de la cible de 5 min.

## 6. Recommandations priorisées

1. **Fiabiliser le niveau métrique (gain attendu le plus fort).** Les 5 extraits aux mesures doublées ou au chiffrage
   faux portent l'essentiel de l'erreur. Pistes : contraindre DuET avec des premiers temps estimés sur l'audio (Beat
   This!) — c'est le gain de 8,8 points OMR-NED rapporté dans la littérature ; tester les hypothèses « mesure × 2 /
   ÷ 2 » et 3/4 vs 4/4 par un score de cohérence (accents, harmonie, densité d'attaques sur les temps forts) ;
   **ajouter un signalement `meter` dans `review.json`** quand les hypothèses sont proches (aucun signalement
   aujourd'hui sur ces erreurs).
2. **Choisir l'armure enharmonique la plus lisible** : à classes de hauteurs égales, préférer ≤ 6 altérations et la
   tonalité dont l'orthographe produit le moins d'altérations accidentelles (règle simple, gain mesuré : −0,45 et
   −0,14 d'OMR-NED sur Schubert et la Polonaise).
3. **Ne pas changer d'armure pour une modulation passagère** : exiger une durée minimale (ex. ≥ 8 mesures et une
   cadence) avant de poser une nouvelle armure, sinon garder l'armure et écrire les altérations ; garder le
   signalement `key` comme suggestion plutôt que l'appliquer d'office.
4. **Vitesse CPU** : passer de 2 à 4 fils quand la machine est libre, exporter Transkun en ONNX (décodage semi-CRF
   à part) et paralléliser transcription et DuET par fenêtres pour passer sous RTF 1 ; précharger les modèles
   (service chaud) pour supprimer la minute de démarrage à froid.
5. **Rubato** : pas de supériorité nette en qualité (meilleure orthographe des tonalités, moins bonne métrique,
   notes moins justes, 4 × plus de mémoire) et licence AGPL : pas de bascule recommandée. En revanche, une
   **combinaison** (armure de Rubato, mesure de p2s) ou un vote entre les deux sur la tonalité est une piste
   d'expérimentation peu coûteuse en banc.
6. **Banc** : étendre à toutes les 74 interprétations du recouvrement (variance entre interprètes), ajouter MUSTER
   si un binaire est disponible, un alignement pré-calculé (parangonar) pour que MV2H passe sur Liszt, la variante
   audio dégradée (Opus/AAC, réverbération) du banc A, et la note humaine d'un pianiste.

## 7. Limites (à lire avant de citer un chiffre)

- **Petits échantillons** : 10 extraits de 60 s (banc A), 12 extraits de 30 s (banc B), une seule interprétation par
  œuvre, 2 fichiers pour la vitesse. Un écart de ±0,05 d'OMR-NED entre p2s et Rubato n'est pas significatif.
- **Extraits courts, toujours en début d'œuvre** : pas de test des reprises, des longues pièces ni de la cohérence
  entre fenêtres (DuET 32 s, Rubato 40 s).
- **Données « faciles »** : piano Disklavier enregistré proprement (MAESTRO). Le banc C (vidéos réelles) reste à faire ;
  les chiffres d'audio réel seront plus bas.
- **Possibles fuites d'entraînement** : les poids de Transkun, DuET et Rubato ont été entraînés sur MAESTRO/ASAP ;
  on a choisi le split test de MAESTRO. *Erratum* : Rubato exclut les enregistrements de test ASAP et n'a pas vu le
  banc B ; DuET (11 pièces sur 12) et Beat This! (`final0`) l'ont vu. La comparaison avec Rubato est donc biaisée en
  notre faveur (cf. `docs/litterature/bilan.md` §7 et `rapport-C.md`).
- **Métriques** : la conversion MusicXML → MV2H est notre code (tempo fictif, tonalité = armure en majeur) ; MV2H non
  calculé sur Liszt (délai DTW) ; MUSTER non intégré (outil non disponible sous forme installable) ; les vérifications
  de présentation sont des heuristiques (seuils relatifs à la référence). OMR-NED de `musicdiff` compte aussi
  les nuances, liaisons et directions, d'où la variante « notes seulement ».
- **Version mouvante** : la chaîne était modifiée pendant le banc ; les résultats valent pour le commit `cfb4bef`.
  Relancer `run.py systems --systems p2s --force && run.py eval` après chaque changement.
- **Licences** : MAESTRO/ASAP en CC BY-NC-SA, Rubato en AGPL : usage interne de mesure seulement, données hors git.
