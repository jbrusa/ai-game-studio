# INSTALL — Procédure d'installation du studio

> **Ce fichier s'adresse à Claude.** L'utilisateur ouvre une session Claude Code dans ce dossier
> et dit : « lance le traitement décrit dans INSTALL.md ». Suis les étapes **dans l'ordre**.
> Tutoie l'utilisateur avec un ton simple et chaleureux, parle en français, explique chaque étape en une ou deux phrases, et ne passe pas à l'étape suivante
> tant que la précédente n'est pas réussie.

Le script `setup/setup.py` fait le travail technique. Lance-le toujours depuis la racine du dossier :

```
python setup/setup.py <action> [paramètres]
```

(Python et non PowerShell, exprès : certains PC d'entreprise bloquent les scripts PowerShell avancés.)
Chaque action affiche à la fin une ligne `RESULT_JSON: {...}` : lis-la pour savoir ce qui s'est passé.
Le script est **relançable** sans risque : il saute ce qui est déjà fait.

---

## Étape 0 — Bon dossier ? Déjà installé ?

Si Git est présent, lance `git remote get-url origin` (une erreur « No such remote » ou « not a git repository » est normale).

- **L'adresse est celle du template** (`jbrusa/ai-game-studio`) : **arrête-toi**. On n'installe pas un jeu dans le template.
  Explique à l'utilisateur comment créer un dépôt pour son jeu (README.md, « Créer un nouveau jeu depuis le template »).
- **Une autre adresse** : le dépôt du jeu existe déjà, en général créé depuis le template. Note-le pour les étapes 1 et 6.
- **Pas d'adresse** : le dépôt sera créé à l'étape 6.

Si `studio.config.json` existe déjà, le studio a déjà été installé (au moins en partie).
Dis-le à l'utilisateur, montre le contenu du fichier, et demande s'il veut **reprendre** l'installation
(refaire les étapes manquantes) ou **arrêter**. En cas de reprise, réutilise les réponses du fichier
au lieu de reposer les questions de l'étape 1, et `python setup/equipe.py list` pour connaître l'équipe en place.

## Étape 1 — Questions (une seule fois)

**D'abord, dans la conversation**, demande un **court descriptif du jeu**, en 2 à 5 phrases libres : ce qu'on y fait, le genre,
l'ambiance, et ce que l'utilisateur imagine pour les personnages, le son et la musique. Attends sa réponse. S'il n'a pas
encore d'idée, ce n'est pas grave : continue, l'équipe restera large.

Pose ensuite ces questions avec l'outil de questions (AskUserQuestion), en deux ou trois salves.
Ne redemande pas ce que le descriptif dit déjà clairement (la 2D, par exemple).

1. **Nom du projet** (texte libre, ex. « Les Ruines d'Ashveil »).
2. **2D ou 3D ?**
3. **Dépôt Git** : `github` (dépôt privé sur GitHub, recommandé pour la sauvegarde) ou `local`.
   Ne pose pas cette question si un dépôt GitHub existe déjà (étape 0) : c'est `github`.
4. **Mode de commit** : `validation` (le directeur montre et attend un oui — recommandé au début) ou `auto`.
5. **Outils externes** utilisés (choix multiple) : Meshy, ElevenLabs, OpenAI images, Suno.
6. **Langue principale de développement** : celle dans laquelle tous les textes sont écrits d'abord (`fr` par défaut).
   Elle est indépendante de la langue de vos échanges, qui reste le français.
7. **Langues disponibles dans le jeu** (choix multiple, plus texte libre) : anglais, espagnol, allemand, portugais du Brésil,
   japonais… ou aucune autre. Explique que chaque texte sera **traduit automatiquement** au fur et à mesure, donc que le jeu est
   multilingue dès le début, que chaque langue consomme des tokens en plus, et que ces choix peuvent **changer à tout moment**
   (en demandant au directeur). Codes Godot : `fr`, `en`, `es`, `de`, `pt_BR`, `ja`, `zh_CN`…
8. **Blender** : l'installer ? (utile en 3D pour retoucher/convertir des modèles ; facultatif)
9. **ffmpeg** : l'installer ? (sert au marketing pour produire des vidéos MP4 et des GIF ; facultatif)
10. **Ton du directeur** : `simple` (simple et chaleureux, sobre) ou `detendu` (chaleureux avec un peu d'humour, rares émojis).
   Montre un exemple court de chaque, sur la même situation, pour qu'il choisisse :
   - simple : « La texture finale du coffre coûte 20 crédits Meshy (il t'en reste 980). Je lance ? »
   - détendu : « Petite question d'argent : la texture finale du coffre coûte 20 crédits Meshy, sur les 980 qu'il te reste. On y va ? »
   À partir de cette réponse, adopte ce ton pour toute la suite de l'installation.

## Étape 1 bis — Composer l'équipe

Tous les agents ne servent pas à tous les jeux. À partir du descriptif et des réponses, **décide** qui garder, puis
**fais valider** par l'utilisateur. Un agent désactivé n'est pas supprimé : on peut le réactiver à tout moment.

Lis la `description` de chaque fichier de `.claude/agents/` et de `.claude/agents-inactifs/` (s'il existe), puis applique ces repères :

| Agent | Garder si… |
|---|---|
| `programmeur-gameplay`, `testeur-qa` | **toujours** (indispensables, le script refuse de les désactiver) |
| `chercheur-web`, `ingenieur-outils` | en principe toujours : ils réparent les outils quand une API change |
| `designer-ui` | le jeu a des menus ou un HUD, donc presque toujours |
| `level-designer` | il y a des niveaux, des cartes ou des lieux à construire ; inutile pour un puzzle à écran unique ou un jeu de cartes |
| `scenariste` | il y a une histoire, des personnages qui parlent, des quêtes ou beaucoup de textes |
| `traducteur` | **toujours** si le jeu a plusieurs langues (le script refuse alors de le désactiver), inutile sinon |
| `artiste-textures` | le jeu a des images : sprites, tuiles, icônes, matériaux |
| `animateur-2d` | jeu **2D** avec des personnages ou des objets animés |
| `modeleur-3d` | jeu **3D** ; en 2D, seulement pour des sprites pré-rendus en 3D |
| `concept-artist` | le style visuel est à inventer ; moins utile sans OpenAI images, ou pour un style minimaliste |
| `artiste-vfx` | il y a des effets : combats, magie, explosions, météo, ambiance marquée |
| `sound-designer` | le jeu a des bruitages ou des voix |
| `compositeur` | le jeu a de la musique |
| `marketing-social` | l'utilisateur veut faire connaître ou vendre le jeu ; inutile pour un essai personnel, et activable plus tard |

- Ne désactive pas un agent seulement parce que son service payant n'est pas choisi : il existe souvent une solution gratuite
  (`tools/procedural/`). Dis-le simplement dans la raison.
- **Dans le doute, garde l'agent** et signale ton hésitation.
- Si un métier manque pour ce jeu (équilibrage complexe, du réseau…), dis-le, sans créer d'agent sans accord.

**Présente la proposition** dans la conversation, dans un tableau : chaque agent, gardé ou désactivé, avec une raison courte
liée à **ce** jeu. Puis demande : « Cette équipe te convient ? » (valider / modifier).

- **Valider** : retiens la liste, tu l'appliqueras à l'étape 4.
- **Modifier** : demande quoi changer, montre l'équipe corrigée, et redemande. Le choix de l'utilisateur l'emporte
  (sauf pour les agents indispensables : explique pourquoi).
- **Pas d'accord clair** : ne désactive personne.

## Étape 2 — Vérifier la machine

**D'abord Python**, indispensable à tout le reste : lance `python --version`.
Ça doit afficher `Python 3.9` ou plus. Si la commande est introuvable, ou si elle ouvre le Microsoft Store
(c'est un faux raccourci de Windows), Python manque :

1. Explique-le, et demande l'accord de l'utilisateur pour l'installer avec winget (licence de Python acceptée par winget).
2. Lance : `winget install --id Python.Python.3.12 -e --source winget --scope user --accept-package-agreements --accept-source-agreements`
3. Le nouveau Python n'est pas encore dans le PATH de cette session. Utilise son chemin complet
   (`%LOCALAPPDATA%\Programs\Python\Python312\python.exe`) à la place de `python` jusqu'à la fin de l'installation,
   et dis à l'utilisateur qu'après un redémarrage de l'app, `python` marchera directement.
   (Si `winget` lui-même est absent : voir plus bas.)

Ensuite :

```
python setup/setup.py check
```

Présente le résultat sous forme de tableau : pour chaque logiciel (winget, Git, Git LFS, Python, Godot,
Blender, ffmpeg, GitHub CLI `gh`), présent ou absent, avec la version.

- `gh` n'est nécessaire que si l'utilisateur a choisi `github`.
- Blender et ffmpeg seulement s'il a répondu oui.
- Si **winget** est absent : explique que c'est le gestionnaire de logiciels officiel de Windows
  (« App Installer » dans le Microsoft Store), demande à l'utilisateur de l'installer, puis recommence l'étape.

## Étape 3 — Installer ce qui manque

**Avant toute installation**, montre la liste exacte de ce qui va être installé, précise que winget
télécharge depuis les sources officielles des éditeurs et **accepte les licences des logiciels**
(Git, Python, Godot, Blender, GitHub CLI), et **attends un « oui » explicite**.

Puis :

```
python setup/setup.py install --packages git,gitlfs,godot,blender,ffmpeg,gh
```

(ne mets dans `--packages` que ce qui manque et ce que l'utilisateur a choisi ; Git LFS est souvent déjà inclus dans Git.)

Les installations peuvent prendre plusieurs minutes : lance la commande en arrière-plan si besoin.
Si Windows affiche une fenêtre de contrôle de compte (UAC), dis à l'utilisateur de l'accepter.
Relance ensuite `python setup/setup.py check` pour confirmer. Si un logiciel installé n'est pas trouvé, c'est souvent
que le PATH n'est pas rafraîchi : le script le recharge, mais au pire il faut fermer et rouvrir l'app.

## Étape 4 — Configurer le projet

```
python setup/setup.py configure --name "<nom>" --description "<descriptif du jeu>" --languages "<fr,en,…>" --dimension <2D|3D> --remote <github|local> --commit-mode <validation|auto> --tone <simple|detendu> --tools "<meshy,elevenlabs,openai_images,suno>"
```
(`--tools ""` si aucun outil externe ; `--languages` : codes de langue, la langue principale **en premier**.)

Le script : crée `studio.config.json` (avec les chemins de Godot et Blender trouvés), renomme le projet
Godot, choisit la scène principale 2D ou 3D, remplace `{{PROJECT_NAME}}` dans les docs, crée `.env`
à partir de `.env.example` s'il n'existe pas.

Applique ensuite l'équipe **validée** à l'étape 1 bis (la liste complète des agents gardés) :

```
python setup/equipe.py set --active <agent1,agent2,…>
```

Les autres sont rangés dans `.claude/agents-inactifs/`. Vérifie que le résultat correspond à ce que l'utilisateur a validé.
Le descriptif est enregistré dans `studio.config.json` → `project.description` ; `/nouveau-jeu` partira de là.

## Étape 5 — Clés API (fait par l'utilisateur)

Uniquement si des outils externes ont été choisis.

1. Ouvre `.env` dans l'éditeur de l'utilisateur. Si l'outil `open_in_editor` existe, utilise-le.
   Sinon, donne le chemin et propose `notepad .env`.
2. Explique : « Colle tes clés après les `=` pour les outils choisis, enregistre, puis dis-moi "c'est fait". »
   Rappelle les liens indiqués dans le fichier et que l'abonnement ChatGPT ne donne pas accès à l'API OpenAI.
3. **Tu ne lis jamais `.env` et tu ne demandes jamais une clé dans la conversation.**
   Si l'utilisateur colle une clé dans la conversation, dis-lui de la révoquer et d'en créer une autre.
4. Une fois que l'utilisateur a dit « c'est fait », teste les clés :

```
python setup/check_keys.py
```

Présente le résultat outil par outil (OK, clé absente, clé refusée, solde si disponible).
En cas d'échec, aide l'utilisateur à corriger, puis reteste.

## Étape 6 — Git

Si le dépôt GitHub existe déjà (étape 0), enregistre d'abord son nom (`compte/depot`) dans
`studio.config.json` → `git.github_repo`, pour qu'il fasse partie du commit.

```
python setup/setup.py git
```

Le script configure Git LFS et fait le commit « [setup] Installation du studio » :
- **dossier sans Git** : il fait d'abord `git init` sur la branche `main`, puis commite tout le studio ;
- **dépôt créé depuis le template** : il ne commite que la configuration du jeu (`studio.config.json`,
  `game/project.godot`, `docs/`) et l'équipe choisie (`.claude/agents/`, `.claude/agents-inactifs/`).

Le champ `origin` du résultat donne l'adresse du dépôt distant (`null` s'il n'y en a pas). Si Git demande un nom et un e-mail (`user.name`/`user.email`)
qui ne sont pas configurés, demande à l'utilisateur ce qu'il veut utiliser et configure-les **pour ce dépôt seulement**
(`git config user.name "..."` sans `--global`), puis relance l'action.

**Si `github` a été choisi :**

1. Vérifie la connexion avec `gh auth status`. Si l'utilisateur n'est pas connecté, demande-lui de taper
   lui-même `! gh auth login` dans la conversation, ou de le lancer dans un terminal, et de suivre les instructions
   (navigateur). C'est lui qui se connecte. Si un envoi échoue ensuite faute d'identifiants, propose-lui
   `gh auth setup-git`, qui permet à Git d'utiliser cette connexion.
2. **Si `origin` existe déjà, ne crée pas de dépôt.** Demande confirmation (« J'envoie la configuration sur `<compte/depot>` ? »),
   puis : `git push -u origin HEAD`. Les points 3 à 5 ne te concernent pas.
3. Sinon, **demande confirmation** avant de créer le dépôt : « Je crée le dépôt privé `<slug>` sur ton compte GitHub et j'y envoie le premier commit ? »
4. Puis : `gh repo create <slug> --private --source . --remote origin --push`
5. Enregistre le nom du dépôt dans `studio.config.json` → `git.github_repo` (commité à l'étape 8).

Rappelle que l'offre gratuite de GitHub limite le stockage Git LFS (environ 1 Go) : les assets 3D et audio
peuvent vite le remplir. On pourra acheter du stockage ou n'envoyer que le code plus tard.

## Étape 7 — Suno (si choisi)

Le script `tools/suno.py` est livré **incomplet** : la documentation de l'API Suno n'est accessible qu'après connexion.

1. Ouvre https://platform.suno.com dans le navigateur intégré (`preview_start` avec cette URL).
2. Demande à l'utilisateur de **se connecter lui-même** dans le panneau, puis de te dire « c'est fait ».
3. Lis la documentation de l'API : authentification, endpoints de génération, suivi des tâches, formats, crédits, solde.
4. Complète `tools/suno.py` en suivant le modèle des autres scripts (`tools/elevenlabs.py`) et ses `TODO`.
   Utilise `tools/common/studio.py` pour la clé, le journal et les statuts.
   Retire la ligne `SUNO_STUB = True`. Complète aussi la fonction Suno de `setup/check_keys.py`.
5. Teste avec une génération courte et bon marché **après accord de l'utilisateur** (cela consomme des crédits).
6. Résume ce que tu as appris de l'API dans `docs/decisions.md`.

## Étape 8 — Vérification finale

1. `python tools/procedural/sfx.py --preset coin --out logs/runtime/test_coin.wav` : le générateur gratuit fonctionne.
2. `python tools/godot/check_project.py --tests` : Godot importe et lance le projet sans erreur.
   (La première ouverture importe les fichiers, elle peut prendre un peu de temps.)
   Puis `python tools/verifier_textes.py` : aucun texte en dur.
3. Tableau de bord : `python dashboard/server.py --check`, puis ouvre-le dans le navigateur intégré
   (`preview_start` avec le nom `dashboard`). Il démarre aussi tout seul à chaque session.
4. `python setup/setup.py doctor` : récapitulatif.

S'il y a eu des modifications depuis le commit d'installation (Suno, `git.github_repo`…), commite-les :
« [setup] Finalise l'installation », et pousse si le dépôt est sur GitHub.

## Étape 9 — Fin

Fais un récapitulatif à l'utilisateur :
- ce qui est installé, avec les versions ;
- les outils externes actifs et leur solde ;
- le dépôt Git (local ou lien GitHub) ;
- l'adresse du tableau de bord ;
- la langue principale et les langues du jeu, modifiables à tout moment ;
- l'équipe active, et les agents désactivés ;
- la suite : « **Ouvre une nouvelle session** dans ce dossier, pour que l'équipe choisie soit chargée, puis tape `/nouveau-jeu`. »

Ajoute une ligne datée dans `docs/decisions.md` : « Installation du studio (2D/3D, remote, mode de commit, outils, agents désactivés et pourquoi) »,
et commite-la comme à l'étape 8.
