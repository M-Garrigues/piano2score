# muscriptor-2026 — MuScriptor : modèle ouvert de transcription multi-instrument

| Champ | Valeur |
|---|---|
| Référence | Simon Rouard, Michael Krause, Axel Roebel, Carl-Johann Simon-Gabriel, Alexandre Défossez (Kyutai, Mirelo AI, IRCAM). *MuScriptor: An Open Model for Multi-Instrument Music Transcription*. ISMIR 2026. arXiv:2607.08168. |
| Lien | https://arxiv.org/abs/2607.08168 · code https://github.com/muscriptor/muscriptor · poids HF `MuScriptor/muscriptor-small` etc. |
| Lecture | intégrale (§3-4, T1-T5) |
| Thème | axe fondation : lois d'échelle, synthétique vs réel, encodeurs auto-supervisés |
| Pertinence | 3 (pour la question fondation) |

## 1. Problème
Les modèles multi-instrument entraînés sur synthétique généralisent mal à la musique réelle mixée.

## 2. Méthode
Transformer décodeur seul (60 M, 100 M, 300 M, 1,3 B) sur mel 5 s + conditionnement par instruments ; trois phases :
pré-entraînement synthétique (1,45 M fichiers MIDI rendus à la volée, > 250 banques de sons), affinage sur
**170 000 enregistrements réels (11 000 h) alignés par synchronisation audio-partition**, post-entraînement par RL
(300 pistes vérifiées, type GRPO simplifié).

## 3. Données et licences
Données internes (dont fournisseurs commerciaux) : non publiées.

## 4. Résultats chiffrés
- T1 (test interne multi-instrument, F1 attaque) : synthétique seul 26,1 ; + réel 52,5 ; + RL **60,4** ; YourMT3+ 32,5.
  « Fine-tuning on real data is essential » (+≈ 20 points).
- Fig. 4 : le pré-entraînement synthétique aide surtout avec peu de réel (fin F1 9,9 → 33,4 avec 1 % du réel) ; à 100 %
  du réel, gain marginal (41 → 42,3).
- **T4, échelle** (réel seul) : attaque F1 60 M 47,7 → 100 M 51,2 → 300 M 52,4 → 1,3 B 53,2 : rendements décroissants
  (+5,5 points pour ×22 paramètres).
- **T5, entrée** : mel 52,4 > CQT 51,7 > **MERT 48,5** > Encodec 39,7 : les représentations auto-supervisées font
  **moins bien** que le spectrogramme.
- Aucun chiffre piano solo (MAESTRO) n'est rapporté.

## 5. Code, poids, licences
Code MIT ; **poids CC BY-NC 4.0** (README vérifié).

## 6. Limites avouées
Notes répétées superposées non représentables ; jeu de test interne ; débuts/fins imprécis sur certains styles.

## 7. Applicable à piano2score
Axe fondation : à l'échelle audio, le levier est **la donnée réelle alignée** (11 000 h, collectée par synchronisation
partition-audio) et le RL sur un petit jeu propre, pas la taille ni les encodeurs auto-supervisés. Pour le piano solo,
déjà riche en données, rien ne montre un gain.

## 8. Effort estimé
—
