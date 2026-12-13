# Banc C3 — évaluation humaine sans vérité terrain (procédure)

Objet : noter des partitions produites par piano2score sur des **cas réels sans partition de référence**
(vidéos d'utilisateurs, arrangements de musique de film ou de jeu, medleys) — ce que les métriques
automatiques des bancs A, B, C1 et C2 ne peuvent pas mesurer. Le kit est réutilisable à chaque version.

Fichiers :

| Fichier | Rôle |
|---|---|
| `grille.csv` | grille vierge (une ligne = un évaluateur × un extrait) |
| `cas.json` | liste des cas : chemin local, extraits, statut des droits (versionnée, **sans contenu**) |
| `../c3_kit.py` | prépare une session anonymisée (`pack`) et agrège les grilles remplies (`agrege`) |

## 1. Ce qu'on note (1 à 5, entiers)

| Critère | Question posée à l'évaluateur | 1 | 3 | 5 |
|---|---|---|---|---|
| **justesse** (notes perçues) | En jouant ou en lisant en suivant l'audio, les hauteurs sont-elles celles qu'on entend ? | une note sur trois ou plus est fausse ou manque ; mélodie méconnaissable | mélodie et basse justes, accords internes approximatifs, quelques notes parasites | rien à corriger, ou 1–2 détails |
| **rythme** (rythme et mesure) | Le chiffrage, les barres de mesure et les valeurs correspondent-ils à ce qu'on entend ? | mesure fausse (temps doublés, barres décalées) ou rythme illisible | mesure juste, quelques figures mal quantifiées (triolets, syncopes, notes décalées) | rythme et mesure comme une édition |
| **lisibilite** | Peut-on la déchiffrer sans effort ? (armure, altérations, ligatures, silences, clés, densité, mise en page) | indéchiffrable sans réécriture | lisible avec effort ; altérations ou clés gênantes par endroits | comme une partition éditée |
| **mains** (mains et voix) | La répartition entre portées et les voix sont-elles jouables et naturelles ? | répartition absurde, croisements constants, accords injouables | jouable mais maladroit par endroits | naturel, voix claires |
| **globale** | Utiliseriez-vous cette partition pour apprendre le morceau ? | non, plus rapide de repartir de zéro | oui, après 15–30 min de corrections | oui, telle quelle |

Champs libres : `temps_correction_min` (estimation du temps pour rendre la partition utilisable),
`defaut_principal` (une catégorie parmi : `notes`, `mesure`, `rythme`, `armure_alterations`, `mains_voix`,
`mise_en_page`, `autre`), `commentaire` (mesures concernées : « m. 12–16 : main gauche une octave trop
haut »). Laisser vide plutôt que deviner ; `NA` si un critère ne s'applique pas.

## 2. Déroulement d'une session

1. **Préparer** (ingénieur) : `.venv-bench/bin/python bench/c3_kit.py pack --session S01 [--avec-references]`
   crée `data/c3/S01/` (hors git) : un dossier par extrait sous un **code aléatoire** (`X7K2…`) avec
   `audio.wav` (l'extrait), `partition.pdf` (la page correspondante) et `grille_S01.csv` pré-remplie
   (codes × évaluateurs). La table de correspondance code → cas est dans `data/c3/S01/cle.json`, que
   l'évaluateur ne voit pas. `--avec-references` ajoute des **extraits d'étalonnage** du banc C2 (partition
   de référence gravée par notre moteur, et notre sortie) mélangés aux autres : ils donnent l'ancrage « 5 »
   et relient la note humaine aux métriques (OMR-NED, MV2H).
2. **Évaluer** (2 pianistes au moins, idéalement 3 ; niveau fin de cycle 2 ou plus) : pour chaque code,
   écouter l'extrait une fois en entier, puis lire / jouer la partition en réécoutant autant que besoin ;
   **10 minutes maximum par extrait** ; noter les 5 critères puis les champs libres. Ne pas comparer les
   codes entre eux, ne pas chercher à reconnaître notre sortie. Ordre des codes : celui de la grille (déjà
   mélangé, différent par évaluateur).
3. **Agréger** (ingénieur) : `.venv-bench/bin/python bench/c3_kit.py agrege --session S01` lit les grilles
   remplies déposées dans `data/c3/S01/remplies/`, écrit `bench/results/c3_S01.md` (moyennes et écarts par
   critère et par cas, accord entre évaluateurs, catégories de défauts) et `bench/results/c3_S01.csv`
   (notes anonymisées : codes et identifiants de cas seulement, **aucun contenu musical**).

Seuil indicatif (protocole §3.4 de `docs/recherche/03-existant-ingestion-evaluation.md`) : note **globale
moyenne ≥ 3,5/5**. Un cas dont deux évaluateurs diffèrent de 2 points ou plus sur un critère est relu
ensemble (on garde les deux notes, on note la raison).

## 3. Droits et confidentialité

- Les œuvres protégées (musiques de film, de jeu, chansons) et leurs enregistrements **ne quittent jamais
  la machine** : ni dans git, ni dans un ticket, ni dans un rapport. Le dépôt ne contient que `cas.json`
  (chemin local, titre, durée) et les notes agrégées.
- Les PDF d'une session sont des reproductions d'œuvres : supprimer `data/c3/<session>/` après agrégation
  si l'œuvre est protégée (`c3_kit.py pack` l'indique).
- Les évaluateurs sont désignés par un code (`E1`, `E2`…), pas par leur nom.

## 4. Ajouter un cas

Ajouter une entrée à `cas.json` : `id`, `titre`, `type` (`medley_jeu`, `video_utilisateur`, …), `droits`
(`protege_local_seulement` ou licence), `sortie_p2s` (dossier local de sortie de `p2s`), `audio` (fichier
local), `extraits` (liste `{debut_s, fin_s, pdf, pages}` ; pour un medley, un extrait par chapitre ou un
sous-ensemble). Choisir des extraits de 30 à 60 s, au début d'une section.
