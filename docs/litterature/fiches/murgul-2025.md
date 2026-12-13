# murgul-2025 — Suivi de temps et premiers temps sur MIDI d'interprétation par Transformer

| Champ | Valeur |
|---|---|
| Référence | Sebastian Murgul, Michael Heizmann (Klangio GmbH, KIT). *Beat and Downbeat Tracking in Performance MIDI Using an End-to-End Transformer Architecture*. SMC 2025. arXiv:2507.00466. |
| Lien | https://arxiv.org/abs/2507.00466 · annotations https://github.com/klangio/midi-beat-tracking |
| Lecture | intégrale |
| Thème | suivi de temps symbolique |
| Pertinence | 2 |

## 1. Problème
Retrouver temps et premiers temps directement depuis le MIDI (sans audio), étape préalable à la quantification.

## 2. Méthode
Encodeur-décodeur T5 qui traduit des fenêtres de MIDI en séquence d'événements temps / premier temps ; prétraitement
dynamique d'augmentation ; fenêtres recousues en post-traitement.

## 3. Données et licences
A-MAPS, ASAP, GuitarSet, Leduc (piano et guitare). Licences des sources NC pour ASAP. Annotations publiées (dépôt
`klangio/midi-beat-tracking`, sans fichier de licence visible).

## 4. Résultats chiffrés
T7, ASAP (F1 %) : **ce modèle temps 78,13 / premiers temps 27,81** ; PM2S 82,95 / 14,14 ; **Beat This! (audio)
76,30 / 61,20**. Sur GuitarSet, Beat This! atteint 88,1 en premiers temps (c'est l'origine probable du « ≈ 88 % »
cité dans notre doc 02, qui ne vaut pas pour le piano).

## 5. Code, poids, licences
Pas de code ni de poids (seulement les annotations). Produit commercial Klangio.

## 6. Limites avouées
Premiers temps nettement en dessous de l'audio ; le symbolique seul manque d'indices (accents, timbre).

## 7. Applicable à piano2score
- Étape 2 : **conserver l'audio pour les premiers temps** (Beat This!) ; le symbolique seul fait 2× moins bien sur
  ASAP. Une fusion audio + MIDI reste une piste ouverte (personne ne la publie sur piano classique).
- Corrige notre doc 02 (« Beat This! ≈ 88 % premiers temps » : faux pour le piano, 61-65 % sur ASAP).

## 8. Effort estimé
Néant à court terme (aucun artefact). Lecture seule.
