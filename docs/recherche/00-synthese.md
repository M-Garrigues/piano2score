# Synthèse de l'état de l'art — piano2score (déc. 2026)

Détails et sources : `01-audio-vers-midi.md`, `02-midi-vers-partition.md`, `03-existant-ingestion-evaluation.md`.
Limite commune : arXiv, Zenodo et Hugging Face étaient bloqués pendant l'étude ; les chiffres tirés des papiers ne sont pas vérifiés à la source (marqués NV / ⚠️ dans les fichiers). Les dépôts GitHub clés (Transkun, DuET, Rubato) ont été vérifiés comme existants.

## Constat
- **Audio → notes : quasi résolu.** Transkun V2 : F1 onset ≈ 98,3 sur MAESTRO, pédale incluse, robuste au bruit.
- **Notes → partition : le vrai problème.** Les concurrents (Klangio, Songscription, Ivory, AnthemScore…) ont des notes justes mais un rythme, une mesure et une séparation des mains faibles. C'est là qu'on peut se différencier (métriques 1 et 2).
- **Nouveautés 2026** : DuET (MIDI/audio → MusicXML lisible, avec un fichier des passages incertains) et Rubato (audio → partition de bout en bout, NeurIPS 2026, meilleur que toutes les chaînes en cascade sur OMR-NED).

## Chaîne recommandée (démonstrateur Python)
| Étape | Choix 1 | Plan B | Licence (code / poids) |
|---|---|---|---|
| Ingestion | yt-dlp + Deno + ffmpeg (LGPL) → WAV mono 44,1 kHz ; envoi de fichier accepté en priorité | — | Unlicense / LGPL |
| Audio → MIDI | **Transkun V2** (pip, CPU ≈ 2 min pour 3 min d'audio) | Kong et al. (ByteDance), exports ONNX existants | MIT / poids entraînés sur MAESTRO (NC-SA) |
| MIDI → partition | **DuET** | Beat This! + MIDI2ScoreTransformer ou PM2S + PS13 / piano_svsep | MIT / **poids CC BY-NC** |
| Corrections | partitura / music21 (règles de présentation maison) | — | permissives |
| Gravure → PDF | **Verovio** (SVG → PDF) | MuseScore 4 CLI | LGPL-3 / GPL |
| Référence de comparaison | **Rubato** (bout en bout) | — | **AGPL-3.0** code et poids |

## Banc d'essai (protocole proposé)
- **A, notes** : `mir_eval` sur MAESTRO v3 (split test) ; seuil indicatif onset F1 ≥ 0,95.
- **B, partition** : 12 œuvres ASAP appariées avec le split test de MAESTRO (74 enregistrements disponibles) ; MV2H, OMR-NED (musicdiff), MUSTER, règles de présentation et note d'un pianiste.
- **C, réel** : 8 vidéos YouTube d'œuvres du domaine public, comparées aux offres gratuites des concurrents.
- **D, vitesse** : RTF, mémoire ; cible moins de 5 min sur CPU pour 5 min d'audio.

## Risques
1. **Licences** : MAESTRO, ASAP, ACPAS et les poids DuET sont non commerciaux ; Rubato est sous AGPL. Un usage commercial demande un accord des auteurs ou un réentraînement sur des données propres.
2. **YouTube** : yt-dlp demande Deno et parfois un PO token ; les IP de datacenter sont souvent bloquées ; les CGU interdisent le téléchargement. En production, l'envoi de fichier doit être la voie principale.
3. **Plafond sur le classique** : environ 11 % d'erreur MUSTER, d'où le besoin d'un mode relecture (les passages incertains signalés par DuET).
4. **Rust** : ONNX + `ort` est faisable pour Transkun (décodage semi-CRF à réécrire) ; DuET et Rubato (transformers seq2seq) sont plus lourds à porter. Une architecture hybride est probable : inférence en conteneur, rendu Verovio en Rust. Serverless : AWS Lambda en CPU suffit, Cloudflare Workers non.
