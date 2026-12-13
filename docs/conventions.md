# Conventions du studio

## Propriétaires des dossiers
| Dossier | Propriétaire |
|---|---|
| `docs/` (sauf `niveaux/`, `scenario/` et `traduction/`), `game/scenes/` (sauf `levels/`), `game/project.godot` | directeur |
| `game/scenes/levels/`, `docs/niveaux/` | level-designer |
| `game/textes/source/`, `game/dialogues/`, `docs/scenario/` | scenariste |
| `marketing/`, `game/marketing/` | marketing-social |
| `game/textes/traductions/`, `docs/traduction/` | traducteur |
| `game/scripts/`, `game/tests/` | programmeur-gameplay |
| `game/addons/`, `tools/` | ingenieur-outils |
| `game/ui/`, `game/assets/fonts/` | designer-ui |
| `game/vfx/`, `game/shaders/` | artiste-vfx |
| `art/concept/` | concept-artist |
| `game/assets/textures/` | artiste-textures |
| `game/assets/animations/` | animateur-2d |
| `game/assets/models/` | modeleur-3d |
| `game/assets/audio/sfx/`, `game/assets/audio/voice/` | sound-designer |
| `game/assets/audio/music/` | compositeur |

Le dossier d'un agent désactivé revient au directeur.
Un agent ne modifie que ses dossiers. Le reste : lecture seule, et demandes au directeur dans le rapport.

## Nommage
- Fichiers et dossiers : `snake_case`, sans accent ni espace (`coffre_bois.glb`, `saut_01.wav`).
- Scènes : `nom.tscn` ; script associé du même nom (`joueur.tscn` + `joueur.gd`).
- Variantes : suffixe `_01`, `_02`…
- Niveaux : `niveau_<nn>_<nom>` (`niveau_01_foret.tscn`).
- GDScript : classes `PascalCase`, fonctions et variables `snake_case`, constantes `SCREAMING_SNAKE_CASE`,
  signaux au passé (`mort`, `piece_ramassee`).
- Nœuds dans les scènes : `PascalCase` explicite (`Joueur`, `CameraApercu`, `ZoneDegats`).

## Godot
- Godot 4 uniquement, GDScript typé. Chemins en `res://`.
- 1 unité = 1 mètre (3D).
- Bus audio : `Master`, `Musique`, `SFX`, `Voix`.
- Commiter les fichiers `.import` et `.uid` ; ne jamais commiter `game/.godot/`.

## Textes du jeu
- **Le jeu avance dans toutes ses langues en même temps.** Un texte ajouté ou modifié est traduit dans la même fonctionnalité.
- Langues : `project.languages` dans `studio.config.json`, la langue principale en premier. Pour les changer : `python tools/langues.py`.
- Même avec une seule langue, aucun texte affiché au joueur n'est écrit en dur dans une scène ou un script.
  On utilise une clé (`tr("UI_MENU_JOUER")`, ou la clé directement dans la propriété `text` d'un `Control`).
- Clés en `SCREAMING_SNAKE_CASE` avec un préfixe : `UI_` (interface), `DLG_` (dialogues), `ITEM_` (objets), `TUTO_` (tutoriel), `MSG_` (messages).
- `game/dialogues/*.json` décrit la structure des dialogues par leurs clés ; les textes eux-mêmes ne sont que dans les CSV.
- Exceptions (titre du jeu, texte de développement) : `auto_translate_mode = 2` sur le nœud, ou `# non traduit` dans un script.
- Textes source dans `game/textes/source/*.csv`, traductions dans `game/textes/traductions/<langue>/*.csv` (mêmes noms, mêmes clés).
- Besoin d'un nouveau texte : indique la clé et le texte proposé dans ton rapport, `scenariste` l'ajoute (ou le directeur, s'il est désactivé).
- Godot transforme chaque CSV en fichier `.translation` à l'import ; `python tools/langues.py sync`
  les déclare ensuite dans `project.godot`. Contrôle : `python tools/verifier_textes.py`.

## Git- `main` toujours jouable ; une branche `feature/<nom>` par fonctionnalité.
- Seul le directeur commite, après QA. Messages : `[domaine] Description à l'impératif`.
- Domaines : code, textes, marketing, niveaux, outils, ui, vfx, art, 3d, textures, audio, musique, docs, assemblage, setup.
- Binaires en Git LFS (voir `.gitattributes`). `.env` jamais commité.

## Fiches de tâches
`docs/taches/AAAA-MM-JJ-<agent>-<sujet>.md`, à partir de `docs/taches/_MODELE.md`. Le rapport de l'agent est collé en bas.

## Crédits
Toute génération externe passe par `tools/` et est journalisée dans `logs/generations.jsonl`.
Essai bon marché d'abord, puis version finale. Accord de l'utilisateur au-delà des seuils de `studio.config.json`.
