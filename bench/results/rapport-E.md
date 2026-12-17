# Banc E — partition sur de la musique jamais vue (17/12/2026)

**Pourquoi.** Nos chiffres de partition étaient contaminés : DuET a vu 11 des 12 œuvres du banc B, et Beat This! /
Explore This! (`final0`) ont vu tout ASAP. Pire, le contrôle fait ici montre que les œuvres « non vues » du test de
Beyer (B04, T01-T03) **ne le sont pas sûrement** : les 14 œuvres sont dans PERiScoPe v1.0 avec la partition ASAP
(y compris les interprétations exactes `Hou02M`, `Duepree08M`, `Kleisen11M`), et PianoCoRe les range toutes dans
son split *train*. Si DuET n'a pas filtré PERiScoPe (le papier ne le dit pas), il les a vues.

## Construction (manifeste `bench/e_manifest.json`, code `bench/e.py`, `run.py E`)

19 extraits de 56-62 s (moyenne 60 s), coupés sur une barre de mesure, 16 œuvres : Bach (6 extraits, 4 œuvres :
BWV 855 fugue, 877 fugue, 849 prélude ×2, 849 fugue ×2), Scarlatti K. 525, Chopin (12 : Rondo op. 1 ×2, Polonaises
op. 26/2 et 44, Valse op. 34/1, 7 mazurkas op. 17/1-4, 33/1, 7/3, 6/2). Audio et vérité de notes exacte : MAESTRO v3
(MIDI Disklavier) ; partitions **kern libres (NIFC premières éditions CC BY 4.0, Sapp, humdrum-tools). Alignement
partition → jeu par DTW sur le MIDI de jeu ; contrôle : 87-100 % des notes de partition retrouvées à ±250 ms
(`results/e_excerpts.csv`). Exclus : 5 extraits à partition PDMX (Haydn XVI:20, XVI:24, Scarlatti K. 213 :
Zenodo HTTP 403) et BWV 877 prélude (encodage sans portées).

| modèle | pourquoi ces extraits sont propres (vérifié par `run.py E --step check`, `results/e_proprete.csv`) |
|---|---|
| Transkun | enregistrements des splits test (8) et validation (11) de MAESTRO ; entraînement sur *train* seulement (validation : sélection du point de contrôle) |
| DuET | aucune œuvre dans ASAP ; 0 interprétation **avec partition** dans PERiScoPe v1.0 (certaines y ont des interprétations sans partition, inutilisables pour l'entraînement apparié). Risque résiduel : Gangqinpu, liste non publique (accès restreint) |
| Beat This! / Explore This! | enregistrements absents d'ASAP, leur seule source MAESTRO. Pas de point de contrôle « sans ASAP » : les `fold0-7` excluent chacun 1/8 de chaque jeu, ASAP compris ; non intégrés (inutiles ici) |
| Rubato | MAESTRO *train* seulement (159 h) et (n)ASAP hors test ; œuvres hors ASAP ; partitions de référence hors PDMX (Rubato a pu voir d'autres éditions des mêmes œuvres en audio synthétique) |

## Résultats (moyennes, IC 95 % bootstrap par œuvre ; détail : `results/tableaux_E.md`, `results/bench_E.csv`)

| système | OMR-NED ↓ | MV2H ↑ | MUSTER % ↓ | orthographe ↑ | chiffrage | armure | nb mesures ±10 % | vérif. /10 |
|---|---|---|---|---|---|---|---|---|
| p2s (défaut) | **0,522** [0,395 ; 0,641] | **0,899** [0,871 ; 0,922] | 14,4 [10,8 ; 18,0] | 0,923 | 0,68 | 0,89 | 0,63 | 8,9 |
| p2s `--key-authors` | 0,522 [0,394 ; 0,641] | 0,904 [0,875 ; 0,931] | 14,4 | 0,923 | 0,68 | **0,95** | 0,63 | 9,0 |
| Rubato | 0,590 [0,490 ; 0,699] | 0,802 [0,763 ; 0,839] | 15,1 [11,6 ; 18,6] | 0,866 | 0,47 | 0,68 | 0,21 | 8,1 |

Écarts appariés p2s − Rubato : OMR-NED −0,068 [−0,210 ; +0,066] (13 extraits gagnés sur 19) ; MV2H +0,097
[+0,057 ; +0,142] (18/19) ; MUSTER −0,7 point [−3,4 ; +1,8]. Par période (OMR-NED) : romantique 0,480 contre 0,683
(Rubato) ; baroque 0,593 contre 0,430 (Rubato bien meilleur sur les fugues de Bach : jusqu'à 0,19 contre 0,86 sur BWV 849).
Notes (Transkun) : F1 attaque 0,991. Rappel des bancs contaminés : p2s 0,418 sur B (vu), Rubato 0,513 sur B.

## Verdicts

- **Bat-on Rubato sur du non vu ?** Oui en moyenne, mais **pas de façon démontrée sur l'OMR-NED** (IC de l'écart
  contenant 0, 16 œuvres) ; oui nettement sur MV2H, chiffrage (+21 pts), nombre de mesures (+42 pts) et armure.
  Le gain est porté par Chopin (mazurkas, valse) ; Rubato reste meilleur sur les fugues de Bach (voix, 2/2).
  Notre OMR-NED passe de 0,418 (vu) à 0,522 (non vu) : le chiffre honnête à citer est **0,52**.
- **`--key-authors` par défaut ?** Oui, sans risque mesurable : sorties identiques sur 18/19 extraits, armure corrigée
  sur le 19e (BWV 855 : 2 ♯ → 1 ♯), aucune perte. Preuve faible (un seul cas) ; à mettre en balance avec la perte
  de BWV 862 sur B, œuvre vue.

## Limites

Répertoire étroit (baroque et Chopin ; pas de classique ni de XXe siècle, faute de partitions libres non vues par
DuET) ; 16 œuvres seulement, d'où des IC larges ; Gangqinpu non vérifiable. Exécutions au commit `d5635af`
(Transkun ONNX par défaut ; DuET PyTorch), 1 fil, `nice 19` (préparation 16-17/12 23:45-00:08 ; systèmes 00:08-01:15,
interrompus 30 min par un redémarrage ; évaluation 01:20-04:30, 3-4 processus).
