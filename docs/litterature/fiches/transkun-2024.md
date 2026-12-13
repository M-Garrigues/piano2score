# transkun-2024 — Transkun V2 : CRF semi-markovien neuronal avec Transformer non hiérarchique

| Champ | Valeur |
|---|---|
| Référence | Yujia Yan, Zhiyao Duan (Univ. Rochester). *Scoring Time Intervals Using Non-Hierarchical Transformer for Automatic Piano Transcription*. ISMIR 2024. arXiv:2404.09466. |
| Lien | https://arxiv.org/abs/2404.09466 · code https://github.com/Yujia-Yan/Transkun |
| Lecture | intégrale |
| Thème | AMT piano, pédales |
| Pertinence | 3 (notre étape 1) |

## 1. Problème
Transcrire notes et pédales comme des intervalles [attaque, fin] avec un décodage exact, sans architecture lourde.

## 2. Méthode
Semi-CRF neuronal : chaque événement (88 touches + pédales) est un intervalle ; score d'intervalle = produit scalaire
de vecteurs k/q/b issus d'un Transformer encodeur seul, non hiérarchique, sur une carte de caractéristiques basse
résolution. Attributs par intervalle : vélocité, position fine d'attaque/fin. 12,9 M paramètres (T1).
Augmentation : ±20 cents, bruit, égaliseur 8 bandes, réponses impulsionnelles.

## 3. Données et licences
MAESTRO v3 (CC BY-NC-SA) ; tests MAPS et SMD.

## 4. Résultats chiffrés
T2, MAESTRO v3 : attaque de note F1 **98,32** ; note avec fin 93,48 ; pédale forte (événement) ≈ 86,4 ; pédale douce
faible (≈ 12-19). Le score produit scalaire bat le module de score de la V1.

## 5. Code, poids, licences
Code **MIT** (LICENSE vérifié). Plusieurs checkpoints (« Model Cards » du README) ; le checkpoint pip par défaut est
« V2 No Pedal Ext » (fins de notes KeyOff affinées depuis V2 Aug). Poids entraînés sur MAESTRO (licence des données
NC : statut juridique des poids à clarifier, voir bilan).

## 6. Limites avouées
Désalignements des annotations MAPS/SMD ; pédale douce mal transcrite ; latence mécanique non modélisée.

## 7. Applicable à piano2score
Étape 1 : reste l'état de l'art en précision piano solo. Conserver la convention KeyOff (Rubato App. B.1). Pistes :
CPU (RTF), robustesse aux enregistrements YouTube (cf. Edwards 2024, cohérence inter-versions ISMIR 2025).

## 8. Effort estimé
Aucun pour l'usage actuel ; export ONNX / quantification int8 : 1-2 semaines.
