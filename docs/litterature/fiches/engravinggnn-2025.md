# engravinggnn-2025 — EngravingGNN : GNN hybride pour la gravure de bout en bout d'une partition de piano

| Champ | Valeur |
|---|---|
| Référence | Emmanouil Karystinaios, Francesco Foscarin, Gerhard Widmer (JKU Linz). *EngravingGNN: A Hybrid Graph Neural Network for End-to-End Piano Score Engraving*. TENOR/SMC 2025 (selon la page de titre et les métadonnées). arXiv:2509.19412. |
| Lien | https://arxiv.org/abs/2509.19412 |
| Lecture | intégrale |
| Thème | gravure : voix, portée, orthographe, armure, hampes, octaviation, clés, durées symboliques |
| Pertinence | 3 (couvre nos défauts voix, orthographe et armure) |

## 1. Problème
Passer d'un MIDI **déjà quantifié** à une partition lisible demande de nombreuses décisions de gravure, traitées
jusqu'ici par des règles ou des modèles séparés.

## 2. Méthode
Graphe de notes (arêtes d'attaque commune, de succession, de recouvrement) ; GNN multi-tâches avec têtes pour voix,
portée, orthographe, armure, hampe, octaviation (8va), clé, durée symbolique ; post-traitement combinatoire.

## 3. Données et licences
J-Pop (partitions de piano pop) et DCML Romantic Corpus (CC BY-NC-SA pour DCML ; J-Pop à vérifier).

## 4. Résultats chiffrés
- J-Pop : voix F1 96,8 ; portée 97,6 ; orthographe 96,3 ; **armure 80,6** ; hampe 85,1 ; octave 99,9 ; clé 96,2 ;
  durée symbolique 87,8.
- DCML (romantique) : voix 90,6 ; portée 91,9 ; orthographe 93,5 ; **armure 50,5** ; hampe 73,6 ; durée 83,3.

## 5. Code, poids, licences
Aucune URL de code dans le papier (vérifié). Les briques de la même équipe (`piano_svsep`, `GraphMuse`, `partitura`)
sont sous MIT.

## 6. Limites avouées
Entrée quantifiée requise ; ni appoggiatures ni liaisons de prolongation ; armure faible sur le romantique.

## 7. Applicable à piano2score
- Étape 4 (règles de gravure) : architecture de référence pour remplacer nos règles `enharmonic`, `clefs`, `ottava`
  et la séparation de voix par un modèle unique, après DuET.
- Chiffres à garder en tête : l'**armure** reste dure pour tout le monde (50-80 %) ; notre 11/12 sur le banc B
  est sans doute optimiste (fuite DuET).

## 8. Effort estimé
Réimplémentation + entraînement (données libres PDMX quantifiées : la tâche se prête à des données synthétiques
puisque l'entrée est quantifiée) : 4-6 semaines.
