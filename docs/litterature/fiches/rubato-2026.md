# rubato-2026 — Rubato : transcription audio → partition de bout en bout avec horodatage

| Champ | Valeur |
|---|---|
| Référence | Nazif Can Tamer, Victoria Ebert, Guang Yang, Noah A. Smith (Univ. Washington, AI2). *Rubato: Transcribing Piano Music with Timestamps*. arXiv:2605.24291, mai 2026 (prépublication). |
| Lien | https://arxiv.org/abs/2605.24291 · page projet https://nctamer.github.io/rubato-transcription · code https://github.com/nctamer/rubato-transcription |
| Lecture | intégrale, annexes B (conventions d'offset, désaccord partition/interprétation) comprises |
| Thème | audio → partition de bout en bout ; aussi AMT et suivi de temps (multi-tâches) |
| Pertinence | 3 (concurrent direct et source d'idées) |

## 1. Problème
Produire directement une partition (deux portées, mesures, chiffrage, armure) depuis l'audio, sans cascade, tout en
gardant les horodatages pour l'alignement.

## 2. Méthode
- Modèle Canary-180M-Flash (FastConformer + décodeur Transformer) entraîné **depuis zéro** (§3).
- Représentation texte **InterMo** (Intervals + Moments) : en-tête de mesure du type `|3/4k-4`, marqueurs de portée
  `PR:`/`PL:`, majuscule = attaque, minuscule = fin. Tokeniseur SentencePiece UnigramLM « Interval-Piece », 8 000 jetons.
- Un seul modèle, plusieurs « dialectes » choisis par l'invite : TAST, TASTlite, A2S, A2Slite, AMT, AMTlite, DBD
  (temps/premiers temps), DBDplus.
- Inférence par fenêtres de 40 s, recouvrement 50 %, faisceau 4.

## 3. Données et licences
MAESTRO 159 h (AMT seulement, CC BY-NC-SA), (n)ASAP 30 h (CC BY-NC-SA), **PDMX synthétisé : 2 071 h**
(DawDreamer + rendu expressif VirtuosoNet, 8 instruments virtuels × 2 salles ; PDMX = domaine public / CC0
majoritairement). **Exclut de l'entraînement les enregistrements de test ASAP (split test MAESTRO, 102) et le test
de Beyer** (§3.3, note 4).

## 4. Résultats chiffrés
- T2, OMR-NED (%) ↓ : **Rubato 64,3** sur ASAP (n = 102), 75,9 sur ATEPP (n = 1 495), 78,7 sur ASAP-Beyer.
  Cascade Transkun → M2ST : 69,1 (ASAP ; M2ST a vu 98/102 pièces de test) et 85,2 (ATEPP). Beat This! → Piano-A2S :
  86,6 ; avec premiers temps oracle : **77,8 (−8,8 points)**. MIDI oracle → M2ST : 69,3 (une MIDI parfaite ne change
  presque rien : le goulot est la conversion).
- T3 (ASAP, F1) : Beat This! premiers temps 64,9 / temps 79,9 ; Rubato DBD 65,2 / 82,6 ; TAST 67,8 / 75,8 ;
  Transkun → PM2S premiers temps 22,4.
- App. B.1 / T5 : la convention **KeyOff** (fins de notes aux relâchés de touche) améliore l'OMR-NED en aval d'environ
  1,5 point vs PedOff (PM2S 92,0 vs 93,6 ; M2ST 85,2 vs 86,6). Le CC64 présente un pic à la valeur 64 : binariser à
  64 est fragile.
- App. B.2 : même avec un alignement parfait, le F1 de notes interprétation↔partition plafonne à 93,4 (4,4 points dus
  aux écarts interprète/partition, 2,2 aux arpèges).
- Débit (§5) : RTFx ≈ 21× (TAST), 9× (AMT), 112× (DBD) sur une L40S, faisceau 4.
- Gemini 3.1 Pro (ABC) : OMR-NED 97,6-98,9, il « récite » des partitions mémorisées au lieu de transcrire.

## 5. Code, poids, licences
Code et point de contrôle (816 Mo) publiés sous **AGPL-3.0** (vérifié lors de la session de cartographie ;
contamination du code serveur si intégré tel quel).

## 6. Limites avouées
Piano classique seulement ; OMR-NED reste élevé ; le suivi des premiers temps reste le facteur limitant ; mesure du
débit sur GPU uniquement.

## 7. Applicable à piano2score
- Banc B : **Rubato n'a pas vu nos pièces** (contrairement à ce que suppose rapport v1 §7) ; la comparaison lui est
  plutôt favorable côté honnêteté, défavorable pour nous (DuET les a vues).
- Idées réutilisables : (a) PDMX synthétisé + rendu expressif pour s'affranchir des licences NC ; (b) en-tête de mesure
  explicite par mesure (chiffrage + armure) dans la cible du modèle ; (c) convention KeyOff (déjà la nôtre via le
  checkpoint pip de Transkun : à préserver) ; (d) mesure « MIDI oracle » pour isoler le goulot.
- Étape 2-3 (temps → partition) : l'expérience « premiers temps oracle −8,8 points » chiffre ce que vaut un meilleur
  suivi de premiers temps.

## 8. Effort estimé
Réutiliser les idées de données : 3-6 semaines (génération PDMX + rendu). Intégration directe : exclue (AGPL, 5 Go
mémoire en inférence chez nous, RTF 0,53 sur notre machine selon rapport v1).
