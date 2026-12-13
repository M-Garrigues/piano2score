# Banc C — conditions réelles (13/12/2026)

Question posée : que devient la chaîne `p2s` (Transkun V2 → Beat This! → DuET → Verovio, réglages par défaut,
`P2S_THREADS=2`) quand l'audio n'est plus un enregistrement de concours propre ? Trois volets :

- **C1** : audio dégradé de façon reproductible, vérité exacte (bancs A et B rejoués sous 11 dégradations).
- **C2** : vrais enregistrements libres de droits, partition de référence alignée sur un extrait.
- **C3** : kit d'évaluation humaine (grille, procédure, cas), premier cas : le medley Mass Effect (local).

Tableaux complets générés : `tableaux_C.md` (`bench/c_report.py`) ; données ligne à ligne : `bench_C1.csv`,
`bench_C2.csv`. Commande : `.venv-bench/bin/python bench/run.py C` (voir `bench/README.md`, section « Banc C »).
Aucun audio ni partition dans le dépôt : manifestes (`bench/c2_manifest.json`, `results/c1_conditions.json`),
empreintes (`results/c1_audio_sha256.csv`, `results/c2_excerpts.csv`) et scripts suffisent à tout reconstruire.

## 1. Chiffres clés

| | Propre | Pire condition | Lecture |
|---|---|---|---|
| A : F1 attaques (10 × 60 s) | 0,986 | 0,928 (téléphone fort, −0,058) | les notes tiennent bien |
| A : F1 attaque+fin | 0,927 | 0,734 (téléphone fort, −0,193) | les **fins de notes** cèdent les premières |
| B : OMR-NED (15 extraits) ↓ | 0,460 | 0,616 (téléphone fort, +0,155) | la **partition** se dégrade bien plus que les notes |
| B : MV2H (13 extraits) | 0,896 | 0,842 (téléphone fort) | MV2H métrique 0,768 → 0,616 |
| B : nombre de mesures à ±10 % | 12/15 | 8/15 (téléphone fort, piano droit) | |
| C2 : 8 enregistrements réels | – | – | F1 ≈ 0,80, OMR-NED 0,513, MV2H 0,845, chiffrage 5/8, armure 7/8, mesures 4/8 |

Message principal : **la transcription audio → notes est robuste ; la mise en partition (niveau métrique,
mesures, phase de la barre de mesure) ne l'est pas.** Sur le banc B, une réverbération de salon fait perdre
0,005 de F1 attaques mais ajoute 0,096 d'OMR-NED.

## 2. C1 — audio dégradé, vérité exacte

Méthode : 12 conditions (`bench/degrade.py`, graine fixe dérivée du nom de condition et d'extrait ; ffmpeg 6.1.1,
version notée dans `c1_conditions.json`) appliquées aux 10 extraits A (MAESTRO, 60 s) et aux 12 extraits B (ASAP,
≈ 30 s), plus **3 extraits d'œuvres du jeu de test de DuET** (`T01` Schubert D899/1, `T02` Debussy *Reflets dans
l'eau*, `T03` Rachmaninov op. 23/4, mêmes règles que B). Codecs recalés par intercorrélation (décalage 0 ms
vérifié). Désaccord = variation de vitesse (soxr), MIDI de référence recalé du même facteur. Piano droit = MIDI de
référence rejoué avec FreePats *Upright Piano KW* (CC0, commit `570f6c6`). 300 exécutions, toutes réussies. Le
propre reproduit exactement le banc v2 (B01 OMR-NED 0,0845, MV2H 0,975 ; A01 F1 0,9859).

| Condition | Δ F1 att. (A) | Δ F1 att.+fin (A) | OMR-NED (B) | Δ OMR-NED | Δ MV2H | Chiffrage | Mesures ±10 % | Extraits +0,05 |
|---|---|---|---|---|---|---|---|---|
| propre | 0,986 | 0,927 | 0,460 | – | – | 13/15 | 12/15 | – |
| codec YouTube 128 (Opus → AAC) | −0,001 | −0,000 | 0,487 | +0,027 | +0,001 | 12/15 | 11/15 | 2 |
| Opus 48 kb/s | −0,001 | −0,004 | 0,463 | +0,003 | +0,002 | 13/15 | 12/15 | 1 |
| AAC 32 kb/s | −0,005 | −0,017 | 0,478 | +0,018 | +0,003 | 13/15 | 11/15 | 2 |
| salon (RT60 0,6 s) | −0,006 | −0,022 | 0,556 | +0,096 | −0,004 | 11/15 | 9/15 | 5 |
| grande salle (RT60 2,2 s, micro loin) | −0,042 | −0,152 | 0,602 | +0,141 | −0,033 | 11/15 | 9/15 | 7 |
| smartphone léger | −0,003 | −0,019 | 0,530 | +0,070 | −0,003 | 11/15 | 10/15 | 3 |
| smartphone fort (300–3400 Hz, RSB 15 dB, AAC 32) | −0,058 | −0,193 | 0,616 | +0,155 | −0,055 | 11/15 | 8/15 | 10 |
| désaccord −25 cents | −0,003 | −0,002 | 0,510 | +0,050 | +0,011 | 10/15 | 10/15 | 3 |
| désaccord +30 cents | −0,006 | −0,012 | 0,537 | +0,077 | −0,012 | 10/15 | 10/15 | 3 |
| piano droit (échantillonné) | −0,009 | −0,114 | 0,588 | +0,127 | −0,030 | 11/15 | 8/15 | 8 |
| combiné (salon + désaccord + smartphone + YouTube) | −0,015 | −0,077 | 0,570 | +0,110 | −0,019 | 10/15 | 9/15 | 5 |

Constats :

1. **Codecs : sans effet notable** (≤ 0,005 de F1, ≤ 0,03 d'OMR-NED). Un lien YouTube ordinaire est un intrant
   acceptable ; le Δ +0,027 du codec 128 vient d'un seul extrait (B04, +0,31), voir point 5.
2. **Réverbération et prise smartphone forte : premiers ennemis.** Les attaques résistent (rappel 0,976 → 0,89–0,91,
   précision ≥ 0,976), les fins de notes s'effondrent (−0,15 à −0,19) : la queue réverbérée est prise pour de la
   tenue. Côté partition, ces durées faussées et une pulsation moins nette se paient en mesures (9/15 et 8/15).
3. **Désaccord de ±25–30 cents : neutre sur les notes** (−0,003/−0,006), mais +0,05/+0,08 d'OMR-NED et chiffrage
   13 → 10/15. La variation de vitesse associée (±1,5 %) suffit à changer certaines décisions métriques : c'est un
   effet de la fragilité métrique (point 5), pas de la justesse.
4. **Timbre de piano droit** : attaques intactes (−0,009), fins de notes −0,114 (amortissement différent), et
   OMR-NED +0,127. Attention : sur B, l'audio « piano droit » est rendu depuis le MIDI de référence, d'où un F1
   attaques plus haut qu'en propre (0,984 contre 0,927) ; seule la comparaison des Δ de partition a un sens.
5. **Instabilité de la correction métrique.** L'extrait le plus touché est presque toujours la Fugue BWV 858 (B02,
   +0,60 à +0,67 d'OMR-NED dans 7 conditions sur 11) : la règle `meter` (MIDI × 0,5), qui la faisait passer de
   0,811 à 0,211 en v2, ne se déclenche plus dès que l'audio bouge un peu, et la partition retombe à 14 mesures au
   lieu de 7. Même mécanisme sur B04 (codec 128 : +0,31). Une partie des Δ ci-dessus est donc du « tout ou rien »
   sur 1 ou 2 extraits ; avec 15 extraits, un Δ moyen inférieur à ≈ 0,03 n'est pas significatif.

**Biais DuET (fuite d'entraînement).** 11 des 12 œuvres du banc B sont dans les données d'entraînement de DuET ;
seule B04 (Beethoven op. 14/2) est dans son jeu de test. Sous-ensemble « test DuET » = B04 + T01–T03 (n = 4) :

| | OMR-NED propre | Δ moyen sur les 11 dégradations | MV2H propre |
|---|---|---|---|
| œuvres du test de DuET (4) | 0,573 | +0,051 (−0,013 à +0,135) | 0,877 |
| œuvres vues par DuET (11) | 0,419 | +0,090 (+0,009 à +0,163) | 0,901 |

Les œuvres non vues sont **nettement moins bien rendues en propre** (0,573 contre 0,419) : les chiffres absolus du
banc B sont flattés par la fuite (ou ces pièces sont plus dures ; n = 4 ne permet pas de trancher). Les Δ de
dégradation ne sont pas plus forts sur les œuvres non vues. **Retenir les Δ, pas les niveaux absolus de B.**

## 3. C2 — enregistrements réels

Méthode (`bench/c2.py`) : la partition de référence (kern de C. Sapp, CC BY-NC-SA 4.0, commit figé ; ou PDMX,
Zenodo 15571083, SHA-256 figé) est rendue au piano échantillonné puis alignée sur l'enregistrement par DTW de
chromas (sous-séquence) ; l'extrait ≈ 30 s est coupé sur une barre de mesure, sans jamais passer par notre
transcription. Vérité de notes **approchée** (`ref_aligned.mid`, F1 à ±100 ms). Validation de l'aligneur sur le
banc B contre les temps forts ASAP : erreur médiane 0,024 s, 89 % des barres à ±150 ms (min 71 %), erreur max.
0,99 s (`c2_validation_alignement.csv`). Reprises développées quand c'est indiqué au manifeste (Für Elise), sinon
l'extrait s'arrête avant la première reprise ou volta ; ornements laissés tels que dans la source (non réalisés
dans la référence : ils comptent comme notes manquantes ou en trop).

| Extrait (licence audio) | F1 ≈ | OMR-NED | MV2H | Chiffrage sortie (réf.) | Armure | Mesures sortie (réf.) | Défaut dominant |
|---|---|---|---|---|---|---|---|
| Schumann, *Träumerei* (Musopen, DP) | 0,813 | 0,468 | 0,762 | 4/4 (4/4) | juste | 7 (6) | levée / phase de mesure |
| Chopin, Valse la m. B150 (Musopen, CC0) | 0,818 | 0,309 | 0,923 | 3/4 | juste | 21 (19) | ligatures, durées |
| Chopin, Prélude op. 28/14 (CC0) | 0,749 | 0,182 | 0,875 | 2/2 (4/4) | juste | 17 (18) | équivalent métrique |
| Chopin, Mazurka op. 24/4 (CC0) | 0,766 | 0,261 | 0,846 | 3/4 | juste | 19 (20) | bon |
| Chopin, Nocturne do m. B108 (CC0) | 0,783 | 0,508 | 0,942 | 2/4 (4/4) | juste | **15 (8)** | mesures coupées en deux |
| Joplin, *Solace*, vieux piano droit (DP déclaré) | 0,760 | 0,893 | 0,776 | **3/4 (2/4)** | juste | **10 (5)** | mètre faux ; référence douteuse (§6) |
| Debussy, *La plus que lente* (OnClassical, CC BY-NC-SA 3.0) | 0,830 | 0,585 | 0,795 | 3/4 | **−5 (−6)** | 21 (21) | armure/enharmonie |
| Debussy, *Doctor Gradus* (OnClassical) | 0,898 | 0,900 | 0,841 | 4/4 | juste | 18 (18) | **phase de la barre de mesure décalée** |
| **Moyenne (8)** | **0,802** | **0,513** | **0,845** | 5/8 | 7/8 | 4/8 à ±10 % | |

Lecture : à F1 de notes comparable (le F1 approché est borné par l'alignement et les ornements), la partition
issue d'un vrai enregistrement est un peu moins bonne que sur le banc B propre (OMR-NED 0,513 contre 0,460 ; MV2H
0,845 contre 0,896). Les erreurs se concentrent sur la **métrique** : niveau doublé (Nocturne, *Solace*) et
surtout phase : *Doctor Gradus* a 90 % des notes justes et le bon nombre de mesures, mais un temps fort décalé ;
musicdiff compte alors 485 « mesures insérées/supprimées », d'où un OMR-NED de 0,90. Le volet réel confirme donc C1.

Couverture : 8 extraits évalués sur les 18 du manifeste (7 Chopin/Debussy/Schumann, 1 ragtime). Les 10 autres
(Joplin *Maple Leaf* et *Entertainer*, Satie *Gymnopédie* et *Gnossienne*, Debussy *Arabesque* et *Clair de lune*,
Für Elise, Chopin op. 28/7 et 17/4, *Solace* au piano à queue) sont hébergés sur Wikimedia Commons, qui renvoie
HTTP 429 depuis plusieurs heures ; ils restent au manifeste (URL, SHA-1, licence) et se reconstruisent avec
`run.py C --part c2`. **Aucune paire libre musique pop, film, jeu vidéo ou jazz** (enregistrement + partition) n'a
été trouvée : non couvert.

Provenance des partitions : aucune ne vient d'ASAP/(n)ASAP ni de PERiScoPe/PianoCoRe (kern Sapp et PDMX), et
aucune de ces œuvres n'est dans ASAP. On ne peut pas vérifier si elles figurent dans Gangqinpu/PERiScoPe (données
d'entraînement de DuET) : la fuite côté œuvre reste possible pour C2.

## 4. C3 — évaluation humaine

`bench/c3_eval_humaine/` : `procedure.md` (protocole en aveugle, au moins 2 évaluateurs, 10 min par extrait,
barème 1–5 avec ancres pour justesse perçue, rythme/mesure, lisibilité, mains, note globale, temps de correction ;
seuil d'acceptation : globale ≥ 3,5), `grille.csv`, `cas.json`. `bench/c3_kit.py pack` prépare une session
anonymisée (codes aléatoires, clé séparée) ; `--avec-references` y mêle des extraits C2 gravés depuis leur
référence pour calibrer les évaluateurs ; `agrege` produit `results/c3_<session>.md|csv`. Premier cas : medley Mass
Effect (8 chapitres de `out/mass_effect_medley_v3/`), **référencé localement uniquement** (œuvre protégée, rien
dans le dépôt ni dans `results/` hormis les notes agrégées). **Aucune note humaine recueillie à ce jour.**

## 5. Principaux défauts en conditions réelles et recommandations (par priorité)

1. **Décision métrique instable** (C1 point 5, C2 Nocturne, *Solace*, *Gradus*) : la correction `meter` est du
   tout ou rien et bascule sous de petites perturbations ; la phase du temps fort n'est pas contrôlée.
   → Rendre la décision continue et robuste (vote sur plusieurs fenêtres ou plusieurs passes de Beat This!,
   marge de confiance, hystérésis) ; ajouter une estimation de la phase du premier temps (levée) ; ajouter au
   banc un test de stabilité (même extrait sous codec 128 : la partition ne doit pas changer).
2. **Réverbération et prises lointaines** : fins de notes et pédale (−0,15 à −0,19 de F1 attaque+fin).
   → Prétraitement de déréverbération ou augmentation des données de Transkun (RI réelles) ; à défaut,
   quantification des durées moins dépendante des fins de notes (durées tirées de la grille et de la pédale).
3. **Prise smartphone forte** : seul cas où les attaques chutent (rappel 0,89).
   → Détecter la bande passante et le RSB à l'entrée et avertir l'utilisateur (« enregistrement de qualité
   téléphone : résultat dégradé ») ; c'est moins coûteux qu'un modèle dédié.
4. **Armure/enharmonie sur la musique modale ou chromatique** (*La plus que lente* −5 au lieu de −6 ;
   armure 14/15 → 11/15 en grande salle) → étendre la règle `enharmonic` aux tonalités à 5–7 altérations.
5. **Rien à faire pour les codecs** : documenter que les liens YouTube/streaming sont acceptés.
6. **Méthode d'évaluation** : publier les niveaux de B **avec** le sous-ensemble sans fuite DuET ; agrandir ce
   sous-ensemble (davantage d'œuvres du test de DuET) ; terminer C2 quand Commons répond ; lancer une première
   session C3 (medley + 4 extraits C2 de calibration).

## 6. Limites (honnêtes)

- **Fuite DuET** : 11/12 œuvres B vues à l'entraînement ; sous-ensemble sans fuite de 4 extraits seulement.
- **Petits échantillons** : 10 A, 15 B, 8 C2. Un seul passage par condition ; la variance due au tout-ou-rien
  métrique rend les Δ < 0,03 d'OMR-NED non significatifs. Pas d'intervalles de confiance.
- **Dégradations simulées** : RI de réverbération synthétiques, chaîne smartphone modélisée (pas de vrai micro),
  piano droit échantillonné rejoué depuis le MIDI de référence (jeu non humain sur B), désaccord par variation de
  vitesse (change aussi le tempo de ±1,5 %).
- **C2 : vérité approchée** (DTW de chromas, F1 à ±100 ms, ornements non réalisés). *Solace* au piano droit est
  douteux : l'aligneur a retenu 5 mesures en 28,6 s (≈ 21 noires/min), soit environ deux fois plus lent que
  prévu, malgré un F1 approché de 0,76 ; à lire avec prudence (ou exclure : moyenne sans lui OMR-NED 0,459).
  *Träumerei* est aligné sur la reprise (t = 47 s), ce qui ne change pas les notes.
- **C2 incomplet** : 10/18 extraits bloqués par la limite de débit de Wikimedia Commons ; pas de pop, film, jeu
  vidéo ni jazz ; licences : DP, CC0, CC BY-SA, CC BY-NC-SA (détail par extrait dans `c2_manifest.json`).
- **MUSTER** (métrique de TimFelixBeyer/amtevaluation, dépôt cloné en `data/tools/amtevaluation`, commit
  `4ef1165`) : **non intégré**, son installation dans l'environnement du banc demande l'accord de l'utilisateur.
- **Temps d'exécution** : les durées de `bench_C1.csv` ont été mesurées sur une machine partagée (autres calculs
  en parallèle, redémarrages) ; ce ne sont pas des mesures de vitesse.
- **C3** : kit prêt, aucune évaluation humaine réalisée.
