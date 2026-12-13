# harmonica-2026 — Harmonica : transcription légère indépendante de l'instrument

| Champ | Valeur |
|---|---|
| Référence | Longshen Ou, Héctor Martel, Joe Hennessy-Priest, Taemin Cho. *Harmonica: Accurate and Lightweight Instrument-Agnostic Music Transcription*. arXiv:2609.04640, sept. 2026. |
| Lien | https://arxiv.org/abs/2609.04640 · démo www.oulongshen.xyz/amt |
| Lecture | partielle (résumé, méthode, comparaison) |
| Thème | AMT légère ; efficacité |
| Pertinence | 2 (vitesse) |

## 1. Problème
Transcrire sur appareil, en temps réel, avec très peu de paramètres et sans dépendre de l'instrument.

## 2. Méthode
Convolution harmonique « multi-profondeur » (dérivée de HD-Conv) qui réduit les paramètres des couches harmoniques ;
famille de tailles (nano → grande).

## 3. Données et licences
Non vérifié.

## 4. Résultats chiffrés
Nano : **26,3 k paramètres, 1 622,5× temps réel**, F1 trame 0,796 (dév.), +14,6 points vs Basic Pitch ; hFT-Transformer
fait moins bien que nano malgré 200× plus de paramètres (sur leur protocole multi-instrument).

## 5. Code, poids, licences
Pas de code trouvé.

## 6. Limites avouées
Non lues en détail ; F1 de trame, pas de note avec fin ni de vélocité.

## 7. Applicable à piano2score
Vitesse : une **pré-passe ultra-légère** pour l'aperçu ou le découpage (silences, chapitres) avant Transkun. Ne
remplace pas Transkun en précision.

## 8. Effort estimé
Réimplémentation : 2-3 semaines ; intérêt secondaire.
