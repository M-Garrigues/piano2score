# beatthis-2024 — Beat This! : suivi de temps précis sans post-traitement DBN

| Champ | Valeur |
|---|---|
| Référence | Francesco Foscarin, Jan Schlüter, Gerhard Widmer (JKU). *Beat This! Accurate Beat Tracking Without DBN Postprocessing*. ISMIR 2024. arXiv:2407.21658. Suite : *Beat This! Live* (Juhász, Schlüter, Widmer, ISMIR 2026, arXiv:2611.34277). |
| Lien | https://arxiv.org/abs/2407.21658 · code https://github.com/CPJKU/beat_this |
| Lecture | intégrale (2024) ; résumé (Live) |
| Thème | temps et premiers temps sur audio |
| Pertinence | 3 (notre étape 2) |

## 1. Problème
Les suiveurs de temps reposent sur un DBN qui impose tempo et mètre fixes ; on veut un réseau qui s'en passe.

## 2. Méthode
Mel 128 bandes à 22,05 kHz ; convolutions + Transformer (6 blocs) alternant attention fréquentielle et temporelle ;
perte BCE tolérante au décalage ; simple sélection de pics. ≈ 20 M paramètres ; variante « small » ≈ 2 M encore
état de l'art en F1 (§5).

## 3. Données et licences
16 jeux (dont ASAP, Ballroom, GTZAN en test). Le checkpoint `final0` est entraîné sur tout sauf GTZAN, **ASAP inclus**
(le README prévient : résultats « unfairly good » sur ces données).

## 4. Résultats chiffrés
GTZAN (T2) : état de l'art en F1 temps et premiers temps sans DBN ; continuité (CMLt/AMLt) moins bonne. Sur ASAP,
premiers temps F1 : 61,2 (Murgul T7) / 64,9 (Rubato T3) ; temps 76,3 / 79,9.
Live (résumé) : version causale, GTZAN temps 86,7 / premiers temps 74,1 vs BeatNet+ 80,6 / 56,5.

## 5. Code, poids, licences
Code **MIT** (vérifié) ; checkpoints publiés (licence des poids : non vérifiée, données d'entraînement mixtes).
Beat This! Live : MIT (vérifié).

## 6. Limites avouées
Continuité faible sans DBN ; erreurs de mètre (doublement/moitié) ; à réduire en paramètres.

## 7. Applicable à piano2score
- Étape 2 : notre banc B est **contaminé** (ASAP dans l'entraînement de `final0`) : les corrections de mètre du
  rapport v2 sont optimistes.
- Vitesse : tester `small0` (8,1 Mo) sur CPU.
- Mètre : combiner les activations avec un décodage structuré (Explore This!, CASM) plutôt qu'avec nos seules règles.

## 8. Effort estimé
`small0` : 0,5 j. Réentraînement sans ASAP pour un banc propre : 1 semaine GPU.
