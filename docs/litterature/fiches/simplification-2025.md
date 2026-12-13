# simplification-2025 — Simplification de partitions de piano à difficulté contrôlée

| Champ | Valeur |
|---|---|
| Référence | Pedro Ramoneda, Emilia Parada-Cabaleiro, Dasaem Jeong, Xavier Serra. *Difficulty-Controlled Simplification of Piano Scores with Synthetic Data for Inclusive Music Education*. arXiv:2511.16228 (v2 nov. 2025). |
| Lien | https://arxiv.org/abs/2511.16228 · démo https://pramoneda.github.io/diff2diff/ |
| Lecture | partielle (méthode, T1-T2) |
| Thème | lisibilité, simplification |
| Pertinence | 2 (fonctionnalité produit) |

## 1. Problème
Produire des versions plus faciles d'une partition MusicXML, sans jeu de données annoté propriétaire.

## 2. Méthode
Paires synthétiques (variations d'une même mélodie et harmonie, classées par un estimateur de difficulté et filtrées
par similarité de style) ; Transformer (RoPE) sur l'encodage LMX de Mayer et al. (OMR pianoforme).

## 3. Données et licences
Partitions MuseScore (`Xmader/musescore-dataset`) ; statut juridique non vérifié.

## 4. Résultats chiffrés
T1 : toutes les stratégies de sélection produisent une simplification dans plus de 65 % des cas ; contrôle de la
difficulté cible et jouabilité rapportés (détail non relu).

## 5. Code, poids, licences
Le résumé v2 annonce la publication de tout (code, données, modèles) ; le corps dit « upon acceptance » : **dépôt non
localisé**.

## 6. Limites avouées
Évaluation humaine limitée ; recherche d'hyperparamètres restreinte.

## 7. Applicable à piano2score
Présentation (priorité 2) : option « version simplifiée » après l'étape 4 ; l'encodage LMX est aussi un format cible
candidat pour un modèle de partition.

## 8. Effort estimé
2-3 semaines si le code est publié.
