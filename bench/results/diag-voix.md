# Diagnostic voix / portées de DuET : faut-il intégrer piano_svsep ?

Date : 2026-12-14. Diagnostic sans retranscription : sorties de la chaîne par défaut v5 (mesure v4 +
`spelling` = variante `pse_notes` de `bench/spell_v5.py`) ; `spelling` ne touche ni aux voix ni aux portées.
Scripts : `bench/diag_voix.py` (métriques, oracle de portée, mesures fautives), `bench/svsep_run.py`
(svsep). Données : `bench/results/diag_voix.csv`, `bench/results/diag_voix_svsep.csv`.

## Méthode
- Notes appariées à la référence comme pour `spelling` (difflib sur les hauteurs MIDI triées par attaque).
  Les erreurs de notes sont exclues : on ne mesure que voix et portées des notes appariées.
- **Portée** : part des notes appariées écrites sur la bonne portée.
- **F1 de voix** : arêtes (note → notes de l'accord suivant de la même voix), avec voix = (portée, n° de voix),
  à la manière de McLeod et de Foscarin et al. 2024. « F1 par main » : même calcul avec voix = portée seule.
  F1 d'accords : paires de notes simultanées d'une même voix.
- **Part de l'OMR-NED due aux portées** : OMR-ED (notes et silences) avant et après un oracle qui remet
  chaque note mal placée sur la bonne portée. musicdiff 4.x ne compte pas les voix (aucun niveau
  « Voicing ») : **la part de l'OMR-NED due aux voix est nulle par construction**.
- MUSTER `HandER` / `VoiceER` (déjà calculés) : incohérents avec l'exactitude de portée mesurée
  (T02 : 87 % contre 8,7 %). Non retenus.

## Résultats par groupe (DuET, chaîne par défaut ; micro-moyennes sur les notes)

| Groupe | n | Portée exacte | F1 voix | F1 par main | F1 accords | voix/portée·mesure (sortie / réf.) | MV2H voix | OMR-ED notes : part due aux portées |
|---|---|---|---|---|---|---|---|---|
| **Non vues** | 14 | **95,2 %** | **0,800** | 0,903 | 0,838 | 1,12 / 1,45 | 0,781 | **3,8 %** (NED 0,565 → 0,553) |
| **C2 réels** | 8 | 95,5 % | 0,837 | 0,935 | 0,900 | 1,19 / 1,33 | 0,781 | **9,0 %** (0,358 → 0,335) |
| B vu (contrôle) | 11 | 97,0 % | 0,851 | 0,949 | 0,810 | 1,08 / 1,33 | 0,877 | 1,9 % (0,364 → 0,357) |

- L'écart vu/non vu est modéré : −1,8 pt de portée et −0,05 de F1 de voix (MV2H voix −0,10).
- DuET **sous-découpe les voix** : 1,12 voix par portée et par mesure contre 1,45 dans la référence. Il
  fusionne les voix en accords (précision d'accords 0,77) et coupe moins de chaînes (rappel des arêtes 0,82).
- La facture vient du nombre de voix, pas de la densité. Sur les non vues, le taux d'arêtes fausses ou
  manquées vaut 7,6 % dans les mesures à 2 voix (une par main). Il passe à 30 % à 3 voix, 38 % à 4 voix et
  58 % à 5 voix ou plus. Les erreurs de portée sont, elles, plus fréquentes dans les mesures les **moins**
  denses (9,5 % dans le quartile le moins dense, contre 2,9 % dans le plus dense) : registre médian, mains
  croisées.

## Où sont les erreurs (mesure k de l'extrait)
1. **Bach, fugue BWV 846** (non vue), mes. 12-19, 4 à 6 voix : 1,48 voix par portée et par mesure contre
   2,05 dans la référence. F1 de voix 0,63, F1 d'accords 0,07 : les entrées du sujet sont fondues en accords.
   Portée exacte 89 % (4 erreurs en m. 19).
2. **Scriabine, op. 8 n° 11** (non vue), mes. 7, 9, 11 et 14 : environ 40 notes et 3-4 voix par mesure,
   F1 de voix 0,59. En m. 9, 7 notes sont sur la mauvaise portée.
3. **Schumann, Träumerei** (C2 réel), mes. 4-5 : les voix intérieures passent d'une main à l'autre. On
   compte 3 erreurs de portée par mesure, pour un F1 de voix de 0,36 et une portée exacte de 86 %.
4. **Debussy, Doctor Gradus** (C2 réel), mes. 11-16 : la figuration en doubles croches change de main.
   4 à 6 notes par mesure sont sur la mauvaise portée (portée exacte 81 %, le pire cas du banc). C'est à elle
   seule l'essentiel des 9 % de C2.
5. Biais de la référence : *Arabeske* de Schumann, F1 de voix 0,35 mais portée exacte 98 %. La référence
   ASAP écrit l'accompagnement en 2,5 voix par mesure, et DuET en 1. Une partie des « erreurs » de voix
   tient donc à une convention d'édition.

## piano_svsep (essai indicatif, `.venv-svsep`, `third_party/piano_svsep`)
Le modèle pré-entraîné réattribue voix et portées des notes de DuET (mêmes notes, durées et mesures ;
environ 10 s par extrait sur CPU). Il a tourné sur les 33 extraits. 3 sorties (P04, P07, C2_13) sont
illisibles par music21 (export partitura) et ont été exclues.

| Groupe | Δ portée exacte | Δ F1 voix | Δ F1 par main | svsep meilleur / pire (portée) |
|---|---|---|---|---|
| Non vues (11) | −5,5 pts | −0,077 | −0,084 | 1 / 8 |
| C2 (7) | −6,8 pts | −0,091 | −0,106 | 0 / 7 |
| B vu (11) | −5,6 pts | −0,089 | −0,088 | 0 / 9 |

Le seul gain concerne la portée de la fugue BWV 846 (+3,5 pts), avec un F1 de voix inchangé (0,625). Les
régressions nettes portent sur les accompagnements en registre médian placés en main droite :
Rachmaninov op. 23/4 (92 → 64 %), Polonaise op. 53 (98 → 77 %), Scriabine (95 → 79 %).
L'OMR-NED se dégrade aussi (+0,085 sur les non vues), mais ce chiffre mêle l'effet de l'export partitura
(silences, ligatures).

**Licence** : code et poids (`pretrained_models/model.ckpt`, versés dans le dépôt) sous MIT, copyright
2024 Institute of Computational Perception. Réserve : le modèle est entraîné sur le DCML Romantic Corpus
(CC BY-NC-SA) et sur un corpus J-Pop, dont la licence est à vérifier.

## Verdict : intégrer svsep **non** (pas en l'état)
- **Le problème est réel mais secondaire.** Les portées pèsent 3,8 % de l'OMR-ED « notes » sur les non vues
  et 9 % sur C2, presque entièrement à cause de Doctor Gradus. Les voix ne comptent pas dans l'OMR-NED.
  L'OMR-NED des non vues (0,565) vient surtout des notes et des mesures entières insérées ou supprimées.
  Même un séparateur parfait ne gagnerait que 0,012 d'OMR-NED sur les non vues.
- **svsep pré-entraîné fait moins bien que DuET** sur nos sorties : −5 à −7 pts de portée et −0,08 de F1
  de voix, dans les trois groupes. Son seul atout est la polyphonie à 4 voix ou plus (fugue), et encore
  pour la portée seulement.
- Condition de réexamen : la seule faiblesse nette de DuET est la polyphonie à 3 voix ou plus (30-58 %
  d'arêtes fausses). Elle justifierait un travail si l'évaluation humaine C3 ou les utilisateurs
  ciblent les fugues et la polyphonie dense. Il faudrait alors **ré-entraîner ou affiner svsep sur des
  sorties de type DuET**, ou écrire une règle locale qui découpe les accords en voix dans les mesures à
  3 voix ou plus, plutôt que brancher le modèle tel quel.
- Effort estimé : branchement tel quel 3-5 j (pont partitura ↔ music21, bugs d'export, réinjection dans
  le MusicXML de DuET), pour un gain négatif aujourd'hui. Avec affinage sur des sorties DuET : 2-3 semaines
  (données, entraînement, banc), gain incertain, au mieux environ −0,01 d'OMR-NED.
