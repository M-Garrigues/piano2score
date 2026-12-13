# clusterseparate-2024 — Cluster and Separate : séparation voix / portée par GNN

| Champ | Valeur |
|---|---|
| Référence | Francesco Foscarin, Emmanouil Karystinaios, Eita Nakamura, Gerhard Widmer. *Cluster and Separate: a GNN Approach to Voice and Staff Prediction for Score Engraving*. ISMIR 2024. arXiv:2407.21030. |
| Lien | https://arxiv.org/abs/2407.21030 · code et modèles https://github.com/CPJKU/piano_svsep |
| Lecture | partielle (méthode, T1-T2) |
| Thème | voix et portées |
| Pertinence | 3 (MIT, directement utilisable) |

## 1. Problème
Répartir les notes d'un MIDI quantifié en voix (y compris homophoniques, avec accords) et en portées (y compris voix
croisant les portées).

## 2. Méthode
GNN qui regroupe les notes d'un même accord (clustering) puis relie les accords d'une même voix (arêtes) ;
post-traitement pour garantir des voix valides ; export MusicXML.

## 3. Données et licences
J-Pop et DCML Romantic Corpus.

## 4. Résultats chiffrés
T1 : gains nets en F1 de voix et en exactitude de portée sur les deux corpus par rapport à l'HMM de Shibata et al.
(baseline) ; chiffres exacts à relire dans T1 (l'extraction PDF mélange les colonnes) — **non vérifié précisément**.
T2 : l'écart se creuse sur les mesures à 3 voix ou plus.

## 5. Code, poids, licences
Code et modèles pré-entraînés **MIT** (LICENSE vérifié).

## 6. Limites avouées
Entrée quantifiée ; pas de prise en compte de l'orthographe ni des durées.

## 7. Applicable à piano2score
Étape 4 : remplacement direct de la séparation de voix de DuET / `readable` dans les passages denses (défaut « voix en
polyphonie dense »). MIT : compatible commercial. Branchement : après quantification DuET, avant export MusicXML
(via `partitura`).

## 8. Effort estimé
Essai sur banc B : 3-5 j (adaptation des formats).
