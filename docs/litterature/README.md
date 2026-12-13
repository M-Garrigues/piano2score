# docs/litterature — base de références de piano2score

Base durable de la revue de littérature (déc. 2026). État : **118 références** indexées, **32 fiches** de lecture.

## Organisation

| Fichier | Contenu |
|---|---|
| `bilan.md` | **Livrable principal** : ce qui manque à notre chaîne par étape et par défaut, pistes classées (impact, effort, licence), verdict « modèle fondation », questions ouvertes, erreurs relevées dans `docs/recherche/`. |
| `index.md` | Tableau de toutes les références, par thème (A à I), avec pertinence 1-3, lu oui/non, disponibilité du code, des poids et des données avec licences, lien. |
| `references.bib` | BibTeX généré depuis `index.md` (clé = `id` de l'index = nom de la fiche). |
| `fiches/<id>.md` | Une fiche par article lu, toutes sur le même gabarit. |

Conventions :
- `id` = `<nomcourt>-<année>` en minuscules (ex. `duet-2026`). Le même `id` sert de nom de fiche et de clé BibTeX.
- Pertinence : 3 = touche directement une étape ou un défaut connu de la chaîne ; 2 = idée ou ressource utile ;
  1 = veille.
- Citations internes : « P§3.1 » = section 3.1 de l'article ; « T2 » = tableau 2 ; « App. B.1 » = annexe.
- **NV** = non vérifié (titre, lieu, licence ou chiffre repris de seconde main). Toute licence marquée « vérifiée »
  l'a été sur le fichier `LICENSE` ou le README du dépôt à la date indiquée.
- Une fiche dit si la lecture est **intégrale** ou **partielle** (et quelles sections).

## Gabarit de fiche (à copier)

```markdown
# <id> — <titre court en français>

| Champ | Valeur |
|---|---|
| Référence | Auteurs. *Titre exact*. Lieu, année. arXiv:XXXX.XXXXX. |
| Lien | https://arxiv.org/abs/… · code … · poids … |
| Lecture | intégrale / partielle (sections lues) |
| Thème | … |
| Pertinence | 1-3 (et pourquoi) |

## 1. Problème
## 2. Méthode            (architecture, entrées/sorties, tokenisation)
## 3. Données et licences
## 4. Résultats chiffrés  (tableaux clés, métriques, jeux de test ; citer T/§)
## 5. Code, poids, licences
## 6. Limites avouées
## 7. Applicable à piano2score   (concret, en nommant l'étape de la chaîne)
## 8. Effort estimé
```

Étapes de la chaîne à nommer dans la section 7 : 0 ingestion (yt-dlp/ffmpeg) · 1 AMT (Transkun) · 2 temps
(Beat This!) · 3 MIDI → MusicXML (DuET) · 4 règles maison (mètre, armure, 8va, tempo, chapitres) · 5 gravure
(Verovio → PDF) · banc d'évaluation (`bench/`).

## Ajouter une référence ou une fiche

1. Ajouter une ligne dans la bonne section de `index.md` (toutes les colonnes ; `lu` = non tant qu'il n'y a pas de fiche).
2. Régénérer `references.bib` (script de génération : lire les lignes du tableau d'`index.md`, une entrée `@misc`
   par ligne ; ou ajouter l'entrée à la main avec la clé = `id`).
3. Si l'article est lu : copier le gabarit dans `fiches/<id>.md`, remplir toutes les sections, passer `lu` à oui.
4. Si la lecture change une conclusion, mettre à jour `bilan.md` (section concernée et date).
5. Vérifier les licences sur le dépôt lui-même (fichier `LICENSE`, fiche HF), pas sur un tiers.

## Méthode suivie pour cette version

Recherche arXiv (API), citations Semantic Scholar et OpenAlex des articles pivots (DuET : 1 citant ; Rubato : 3 ;
Transkun : 37 ; M2ST : 22 ; Beat This! : 77 ; PM2S via OpenAlex), Zenodo pour les actes ISMIR ; lecture plein texte
des PDF ; vérification des licences sur les dépôts GitHub et Hugging Face.
