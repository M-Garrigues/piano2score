# ariamidi-2025 — Aria-MIDI : un million de MIDI de piano par transcription massive

| Champ | Valeur |
|---|---|
| Référence | Louis Bradshaw, Simon Colton (QMUL). *Aria-MIDI: A Dataset of Piano MIDI Files for Symbolic Music Modeling*. ICLR 2025. arXiv:2504.15071. Modèles associés : Aria (pré-entraînement symbolique, arXiv:2506.23869) et Aria-AMT. |
| Lien | https://arxiv.org/abs/2504.15071 · https://github.com/loubbrad/aria-midi · https://github.com/EleutherAI/aria-amt · https://github.com/EleutherAI/aria |
| Lecture | partielle (§2-3, coûts, licences) ; Aria SSL : résumé |
| Thème | axe fondation : pseudo-étiquetage massif ; modèles symboliques pré-entraînés |
| Pertinence | 2 |

## 1. Problème
Les corpus symboliques de piano sont petits (MAESTRO 200 h) ; on veut une base à l'échelle « web » pour pré-entraîner
des modèles symboliques.

## 2. Méthode
LLM (Llama 3.1) qui classe les métadonnées YouTube ; classifieur audio (entraîné avec pseudo-étiquettes issues de
séparation de sources) pour segmenter le piano solo ; transcription par **Aria-AMT** (choisi pour sa robustesse).

## 3. Données et licences
**> 1 M fichiers, ≈ 100 000 h** (800 973 fichiers / 66 650 h après déduplication). **CC BY-NC-SA 4.0** (dataset) ;
outils et modèles Aria **Apache-2.0**.

## 4. Résultats chiffrés (ordres de grandeur de coût)
Transcription de 100 629 h d'audio : **765 h de GPU H100** (lot 128) ; classification : 20 h A100 ; séparation de sources
du corpus d'inférence : ≈ 5 000 h A100. Aria (2506.23869) : pré-entraînement sur ≈ 60 000 h de MIDI, puis affinage
avec « quelques centaines » d'exemples étiquetés pour des tâches de classification.

## 5. Code, poids, licences
Pipeline et modèles Apache-2.0 ; données NC.

## 6. Limites avouées
Qualité de transcription hétérogène ; droits des enregistrements sources.

## 7. Applicable à piano2score
- Axe fondation : le **pseudo-étiquetage à l'échelle** coûte ≈ 1 000 h GPU : accessible à une petite équipe. Mais il
  produit du MIDI de jeu, pas des partitions : il nourrit l'étape 3 seulement si on y ajoute des cibles de partition.
- Aria (Apache-2.0) est un encodeur symbolique pré-entraîné **libre** candidat pour initialiser un convertisseur
  MIDI → partition (non testé dans la littérature lue).

## 8. Effort estimé
Essai d'initialisation par Aria d'un convertisseur : 3-4 semaines.
