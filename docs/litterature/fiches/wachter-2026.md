# wachter-2026 — Quantification rythmique conditionnée par les temps (Klangio)

| Champ | Valeur |
|---|---|
| Référence | Maximilian Wachter, Sebastian Murgul, Michael Heizmann (Klangio GmbH, KIT). *Transformer-Based Rhythm Quantization of Performance MIDI Using Beat Annotations*. arXiv:2604.22290 (2026). Lieu d'après Semantic Scholar/OpenAlex : International Conference on Smart Multimedia (ICSM) 2025, **pas ICASSP**. Version courte : *Beat-Based Rhythm Quantization of MIDI Performances*, AES AIMLA 2025 Late Breaking Demo, arXiv:2508.19262. |
| Lien | https://arxiv.org/abs/2604.22290 · https://arxiv.org/abs/2508.19262 |
| Lecture | intégrale (2604.22290) ; résumé (2508.19262) |
| Thème | quantification conditionnée par les temps |
| Pertinence | 3 (correspond exactement à notre architecture Beat This! + convertisseur) |

## 1. Problème
Quantifier le rythme d'un MIDI expressif en s'appuyant sur des temps et premiers temps donnés (issus d'un suiveur
audio), au lieu de laisser le modèle inférer le mètre.

## 2. Méthode
- T5 minuscule (2 couches, d = 128). Prétraitement « basé temps » : chaque note est codée relativement au temps qui la
  précède ; grille de 1/12 de temps ; segments de 2 mesures ; faisceau 5.
- Correspondance un pour un (pas de fusion d'ornements). Entraîné sur piano et guitare.

## 3. Données et licences
ASAP (CC BY-NC-SA) et données guitare ; temps a priori = **annotations de vérité terrain** dans l'évaluation.

## 4. Résultats chiffrés
ASAP, MUSTER : erreur d'attaque 12,30, de fin 28,30 (M2ST : 15,55 / 23,84). F1 d'attaques 97,3 %, exactitude des
valeurs de notes 83,3 %. **Comparaison biaisée : temps oracle** pour ce modèle, pas pour M2ST.

## 5. Code, poids, licences
Aucun code ni poids trouvés (Klangio est une entreprise ; produit commercial).

## 6. Limites avouées
Dépend de la qualité des temps fournis ; pas de voix ni d'ornements ; résultats avec temps réels non rapportés.

## 7. Applicable à piano2score
- Étape 2→3 : confirme notre choix « Beat This! puis quantification sur la grille » et propose un modèle **minuscule**
  (≈ CPU instantané) qu'on pourrait entraîner nous-mêmes sur données libres (partitions PDMX rendues).
- Mesure à reproduire : notre chaîne avec premiers temps oracle (ASAP annoté) pour chiffrer le plafond.

## 8. Effort estimé
Réimplémentation + entraînement : 2-4 semaines (modèle petit, GPU modeste).
