# Studio de jeu Godot avec Claude

Un **template de dépôt GitHub** pour créer des jeux vidéo avec **Claude Code** et **Godot 4**.
Claude joue le rôle de **directeur**, entouré de **16 sous-agents spécialisés** (code, niveaux, scénario, traduction, 2D, 3D, son, musique, marketing…), activés selon le jeu,
d'outils qui appellent les services d'IA externes (Meshy, ElevenLabs, OpenAI images, Suno) et d'un **tableau de bord** en direct.

---

## Un dépôt template

Ce dépôt, `jbrusa/ai-game-studio`, est un **template repository** GitHub : un moule qui sert à créer des jeux,
pas un jeu lui-même. **Un jeu = un nouveau dépôt** créé à partir de ce template.

- Le nouveau dépôt reçoit une copie de tous les fichiers de la branche `main`, avec un historique neuf (un seul commit).
- Il est **indépendant** : ce que tu fais dans un jeu ne touche ni le template, ni les autres jeux.
- L'inverse est vrai aussi : une amélioration du template n'arrive pas toute seule dans les jeux déjà créés
  (voir [Faire évoluer le template](#faire-évoluer-le-template)).
- Le template est privé : pour l'utiliser, il faut y avoir accès.

> **Ne lance ni `INSTALL.md` ni `/nouveau-jeu` dans le dossier du template.** L'installation y écrirait le nom
> et les réglages d'un jeu précis. Fais-le toujours dans le dépôt créé pour le jeu.

---

## Créer un nouveau jeu depuis le template

**Prérequis** : Windows 10/11 avec **winget** (« App Installer » du Microsoft Store, présent par défaut sur Windows 11),
**Git**, et **GitHub CLI** connecté à ton compte (`gh auth login`, puis `gh auth setup-git`).
Le reste (Python, Godot, Blender, ffmpeg) peut être installé par la procédure.

### 1. Créer le dépôt du jeu

En ligne de commande, depuis le dossier où tu ranges tes projets (et non depuis celui du template) :

```powershell
gh repo create mon-jeu --template jbrusa/ai-game-studio --private --clone
```

Le dépôt privé `mon-jeu` est créé sur ton compte, et copié dans un sous-dossier `mon-jeu`.

Ou depuis le site : ouvre [le template](https://github.com/jbrusa/ai-game-studio), clique sur
**Use this template** → **Create a new repository**, choisis un nom et **Private**, puis récupère le dépôt :

```powershell
gh repo clone mon-jeu
```

### 2. Installer le studio dans ce dépôt

1. Ouvre l'app Claude, onglet **Code**, et choisis le dossier `mon-jeu` comme dossier de projet.
2. Écris : **« lance le traitement décrit dans INSTALL.md »**.
3. Claude te demande un **court descriptif du jeu** et te pose quelques questions (nom, 2D/3D, langues, mode de commit, outils externes, ton du directeur),
   puis te **propose une équipe** d'agents adaptée : tu la valides ou tu la modifies. Ensuite, il vérifie ta machine,
   installe ce qui manque **après ton accord**, configure le projet, puis te demande de coller tes clés API
   dans `.env` (il ne les voit jamais).
4. Il reconnaît le dépôt créé depuis le template, y commite la configuration du jeu, et l'envoie sur GitHub avec ton accord.

### 3. Lancer le jeu

Ouvre une **nouvelle session** dans le même dossier (pour charger l'équipe choisie), puis tape **`/nouveau-jeu`**.
Claude part du descriptif donné à l'installation, et tu complètes ton idée.

### Sans GitHub

Sur la page du template, choisis **Code** → **Download ZIP**, décompresse l'archive et renomme le dossier.
Ouvre-le dans l'app Claude, écris **« lance le traitement décrit dans INSTALL.md »** et réponds `local` pour le dépôt.
Évite de copier directement le dossier du template : son `.git` caché suivrait, et le jeu serait poussé dans le template.

---

## Comment ça marche

### Le directeur et son équipe

```
                       Toi
                        │  idées, validations
                        ▼
              ┌───────────────────┐
              │     DIRECTEUR     │  session Claude Code principale (règles : CLAUDE.md)
              │ GDD · plan · Git  │
              └─────────┬─────────┘
        fiches de tâches │ ▲ rapports (STATUT : TERMINÉ / PARTIEL / BLOQUÉ)
                         ▼ │
  ┌──────────────┬──────────────┬──────────────┬──────────────┐
  code · niveaux · scénario · traduction · outils · UI · VFX · concept art · textures · animation 2D · 3D · son · musique · marketing · QA · recherche web
```

- **Le directeur** (la session Claude Code principale) est aussi **game designer** et **directeur artistique** : il propose, tu tranches.
  Il conçoit, découpe le travail, délègue, assemble, fait vérifier et commite.
- **Les sous-agents** sont dans `.claude/agents/`. Chacun a son métier, ses outils et **ses dossiers à lui** :
  ils peuvent donc travailler **en parallèle** sans se marcher dessus.
- Contraintes de Claude Code à connaître :
  - un sous-agent ne peut pas lancer d'autres sous-agents, et ils ne se parlent pas entre eux : **tout passe par le directeur** ;
  - un sous-agent ne peut pas poser de question en cours de route : il termine avec un rapport, `BLOQUÉ` s'il lui manque quelque chose ;
  - un sous-agent ne connaît pas la conversation : tout ce qu'il doit savoir est dans sa **fiche de tâche** (`docs/taches/`).

### L'équipe

| Agent | Rôle | Outils | Propriétaire de |
|---|---|---|---|
| **directeur** | Conçoit, délègue, assemble, commite | tous | `docs/` (sauf `niveaux/`, `scenario/`, `traduction/`), `game/scenes/` (sauf `levels/`), `project.godot`, Git |
| `programmeur-gameplay` | Mécaniques, contrôles, IA, systèmes, tests | GDScript | `game/scripts/`, `game/tests/` |
| `level-designer` | Plans de niveaux, greybox, placement, rythme, habillage | Godot (CSG, TileMap) | `game/scenes/levels/`, `docs/niveaux/` |
| `ingenieur-outils` | Scripts `tools/`, plugins d'éditeur, pipeline | Python, GDScript `@tool` | `tools/`, `game/addons/` |
| `scenariste` | Histoire, personnages, dialogues, quêtes | écriture, CSV Godot | `game/textes/source/`, `game/dialogues/`, `docs/scenario/` |
| `traducteur` | Traductions, glossaire | CSV Godot, `verifier_textes.py` | `game/textes/traductions/`, `docs/traduction/` |
| `designer-ui` | Menus, HUD, thèmes, polices | Godot (Control) | `game/ui/`, `game/assets/fonts/` |
| `artiste-vfx` | Shaders, particules, effets | gdshader, GPUParticles | `game/vfx/`, `game/shaders/` |
| `concept-artist` | Pistes de style, concepts, références pour la 3D | OpenAI images | `art/concept/` |
| `artiste-textures` | Textures, icônes, sprites, fonds | OpenAI images, procédural | `game/assets/textures/` |
| `animateur-2d` | Animation des sprites, squelettes 2D | Godot (SpriteFrames, Skeleton2D) | `game/assets/animations/` |
| `modeleur-3d` | Modèles 3D | Meshy, Blender | `game/assets/models/` |
| `sound-designer` | Effets sonores, voix | ElevenLabs, procédural | `game/assets/audio/sfx/`, `voice/` |
| `compositeur` | Musiques, jingles | Suno, ElevenLabs Music, procédural | `game/assets/audio/music/` |
| `marketing-social` | Textes promo, captures, vidéos, motion design, visuels, publications réseaux | Godot Movie Maker, ffmpeg, OpenAI images | `marketing/`, `game/marketing/` |
| `testeur-qa` | Lance Godot, tests, captures, verdict | Godot sans fenêtre | rien (lecture seule) |
| `chercheur-web` | Doc Godot, doc des API, références, licences | recherche web | rien (rapporte) |

### Activer ou désactiver des agents

Tous les agents ne servent pas à tous les jeux : `modeleur-3d` est inutile dans un jeu de cartes, `animateur-2d` dans un jeu 3D.
L'équipe est choisie à l'installation, à partir du descriptif du jeu et avec ta validation, et peut changer ensuite.

- Demande-le simplement au directeur (« désactive le compositeur »), ou utilise le script :

```powershell
python setup/equipe.py list
```

```powershell
python setup/equipe.py disable --agents modeleur-3d
```

```powershell
python setup/equipe.py enable --agents modeleur-3d
```

- Un agent désactivé est rangé dans `.claude/agents-inactifs/` : Claude ne le voit plus, il disparaît du tableau de bord,
  et tu peux le réactiver quand tu veux. Ouvre une nouvelle session après un changement.
- `programmeur-gameplay` et `testeur-qa` sont indispensables et restent toujours actifs, comme `traducteur` si le jeu a plusieurs langues.
- Dans le template, **tous les agents restent actifs** : le choix se fait dans chaque jeu.

### Marketing et ton du directeur

- **Le marketing prépare, tu publies** : textes, captures, vidéos et publications sont rangés dans `marketing/`,
  mais l'agent ne poste jamais rien lui-même. Pour le suivi des réseaux, colle-lui tes statistiques ou les commentaires.
- **Le ton du directeur** se choisit à l'installation : `simple` ou `detendu` (avec un peu d'humour). Pour en changer, dis-le-lui.

### Un jeu multilingue dès le départ

À l'installation, tu choisis la **langue principale de développement** et les **langues du jeu**. Ensuite, tout avance en même temps :
chaque texte ajouté ou modifié est traduit automatiquement par `traducteur`, dans la même fonctionnalité.

- Aucun texte n'est écrit en dur : les scènes et le code utilisent des clés, les textes sont dans `game/textes/`.
- `verifier_textes.py` signale les textes en dur et les traductions manquantes ou périmées. Le directeur ne commite pas tant qu'il en reste.
- Pour changer les langues, demande-le au directeur (« ajoute l'espagnol », « passe la langue principale en anglais »), ou utilise le script :

```powershell
python tools/langues.py ajouter --langue es
```

Les voix enregistrées ne sont pas traduites automatiquement, car elles coûtent des crédits dans chaque langue.

### Ce que Claude fait bien, et où il a besoin des outils externes

| Domaine | Niveau | Comment |
|---|---|---|
| Code, outils, niveaux (greybox), UI | Excellent à très bon | Claude directement |
| Histoire, dialogues, traduction | Bon à très bon | Claude directement ; fais relire les traductions avant une sortie commerciale |
| VFX | Bon | Shaders et particules écrits par code |
| Concept art, textures | Bon avec OpenAI images | Claude écrit les prompts, choisit, documente |
| Animation 2D | Correct à bon | Pièces détachées ou par code ; limite : l'image par image dessinée par IA manque de cohérence |
| 3D | Bon avec Meshy (stylisé) | Concept → image vers 3D ; limite : personnages réalistes détaillés |
| SFX, voix | Bon avec ElevenLabs | Procédural gratuit pour les prototypes |
| Musique | Bon avec Suno / ElevenLabs | Chiptune procédural gratuit pour les prototypes |

**Le secret de la cohérence** : `docs/direction-artistique.md`. Tous les agents qui génèrent du contenu
y puisent les mêmes **blocs de prompts de base** (style, palette, ambiance sonore).

### Le déroulé d'une fonctionnalité (`/nouvelle-feature`)

```
Ton idée → directeur : cadrage + budget de crédits + branche feature/x
         → fiches de tâches (docs/taches/)
         → vague 1 : concept-artist ∥ level-designer (plan + greybox)
         → vague 2 en parallèle : code ∥ 3D ∥ textures (puis animation 2D) ∥ son ∥ musique ∥ UI ∥ VFX
         → vague 3 : level-designer habille le niveau
         → directeur assemble → testeur-qa vérifie (est-ce que ça marche ?)
         → revue du directeur (piliers du GDD, direction artistique) → tu essaies le jeu et donnes ton avis
         → commit (avec ta validation, ou automatique) → fusion dans main
```

### Les commandes

| Commande | Ce qu'elle fait |
|---|---|
| `/nouveau-jeu` | De l'idée au GDD, à la direction artistique et au plan de production |
| `/nouvelle-feature` | Une fonctionnalité de bout en bout (branche, délégation, QA, commit) |
| `/verifier` | Passe QA complète |
| `/bilan` | Tokens, crédits, avancement |

---

## Git et le suivi des modifications

- **Ce qui est suivi** : tout le texte (code `.gd`, scènes `.tscn`, ressources `.tres`, shaders, docs, agents, outils)
  avec Git classique, et les **binaires** (`.glb`, `.png`, `.wav`, `.mp3`, `.ogg`…) avec **Git LFS** (voir `.gitattributes`).
- **Jamais suivis** : `.env` (tes clés), `game/.godot/` (cache de Godot), `logs/runtime/`, le contenu d'`inbox/`.
- Les fichiers `.import` et `.uid` de Godot **sont** commités (sinon les références se cassent).
- **Qui commite** : seulement le directeur, et seulement **après un passage QA réussi**. Les sous-agents ne commitent jamais.
- **Mode de commit** (`studio.config.json` → `git.commit_mode`) :
  - `validation` : le directeur te montre les changements et le message, et attend ton « oui » ;
  - `auto` : il commite seul après chaque étape validée, puis te prévient.
- **Branches** : `main` est toujours jouable ; une branche `feature/<nom>` par fonctionnalité.
  Pour travailler sur deux fonctionnalités en même temps, l'app peut donner à chaque session son propre *worktree*.
- **Messages** : `[domaine] Description` (ex. `[audio] Ajoute les sons de saut`).
- **Traçabilité des assets** : chaque génération est notée dans `logs/generations.jsonl` (outil, agent, prompt,
  fichier, crédits), commité avec l'asset. On sait toujours d'où vient un fichier, et on ne repaie pas ce qui existe déjà.
- **GitHub** (facultatif) : dépôt privé, créé à partir du template. Attention, l'offre gratuite limite le stockage LFS (environ 1 Go).

---

## Le tableau de bord

Il démarre tout seul à chaque session (hook `SessionStart`) sur **http://localhost:8765**.
Demande au directeur de l'ouvrir dans le navigateur de l'app, ou ouvre-le dans ton navigateur.

- **Alerte rouge « Le directeur attend ton aval »** dès que Claude Code attend une autorisation de ta part,
  et alerte orange quand il attend ta réponse. Active « Alerte sonore et notification » pour un bip et une notification Windows.
  Tu réponds toujours dans Claude Code.
- **Bandeau du haut** : tokens (total, sortie, entrée, cache lu) et crédits par outil, avec le bouton d'actualisation des soldes.
- **L'équipe du studio** : le directeur en pleine largeur, puis les agents actifs en grille de 5 colonnes. Chaque tuile montre l'icône de l'agent,
  son état (au travail, en attente, bloqué, terminé), ce qu'il fait, sa fiche de tâche et ses tokens, avec une silhouette en filigrane.
  L'ordre des tuiles est fixé dans `dashboard/server.py` (`ORDRE_EQUIPE`).
- **Panneaux à droite** : deux onglets, chacun avec une pastille qui compte ses éléments. Un seul panneau s'ouvre à la fois, et les deux sont fermés par défaut.
  - **Historique** : les dernières générations et le flux d'activité. Clique sur une tuile de l'équipe pour n'afficher que l'historique de cette personne (la croix à côté du titre retire le filtre, et rouvrir par l'onglet aussi) ;
  - **Commits** : les commits du dépôt Git, toutes branches confondues, avec leur date, leur branche, leur auteur et leur message ;
- Personnalisation : icônes (Font Awesome 6, chargé depuis internet) et silhouettes de chaque agent dans `dashboard/static/app.js`
  (objet `AGENTS`), images dans `dashboard/static/img/`.

Comment c'est branché : des *hooks* Claude Code (`.claude/settings.json` → `.claude/hooks/dashboard_event.py`)
écrivent l'état dans `logs/runtime/`, les agents déclarent leur statut avec `tools/status.py`,
et `dashboard/server.py` (Python standard) lit tout ça.

---

## Les outils externes et les crédits

| Service | Script | Utilisé par | Coût mesuré |
|---|---|---|---|
| Meshy | `tools/meshy.py` | modeleur-3d | exact (solde avant/après) |
| ElevenLabs | `tools/elevenlabs.py` | sound-designer, compositeur | exact (compteur de l'abonnement) |
| OpenAI images | `tools/openai_images.py` | concept-artist, artiste-textures | estimé (tokens × tarifs de `studio.config.json`) |
| Suno | `tools/suno.py` | compositeur | complété à l'installation (doc derrière connexion) |
| Gratuit | `tools/procedural/` (sfx, music, texture) | tous | 0 |
| Gratuit | `tools/godot/record.py` (vidéos du jeu) | marketing-social | 0 |

Garde-fous :
- les clés sont dans `.env`, **que Claude n'a pas le droit de lire** (règle dans `.claude/settings.json`) ;
- chaque fiche de tâche a un budget, et on fait toujours un essai bon marché d'abord ;
- au-delà des seuils de `studio.config.json` → `budget.confirm_above`, le directeur te demande ton accord ;
- un asset déjà payé n'est jamais écrasé sans `--force`.

À savoir : un abonnement ChatGPT **ne donne pas** accès à l'API OpenAI (compte platform.openai.com séparé).
Pour Suno, si l'API n'est pas utilisable, le compositeur te prépare des prompts : tu génères sur suno.com,
tu déposes le fichier dans `inbox/`, et il l'intègre avec `tools/import_inbox.py`.

---

## Arborescence

```
studio/
│
├── INSTALL.md                  ← procédure lue par Claude : « lance le traitement décrit dans INSTALL.md »
├── README.md                   ← ce fichier
├── CLAUDE.md                   ← rôle, méthode et règles du DIRECTEUR
├── studio.config.example.json  → copié en studio.config.json à l'installation (nom, 2D/3D, langues, Git, ton, outils, budgets)
├── .env.example                → copié en .env : tes clés API                                   [jamais commité]
├── .gitignore
├── .gitattributes              ← quels fichiers passent par Git LFS
│
├── .claude/
│   ├── settings.json           ← hooks du tableau de bord, autorisations, interdiction de lire .env
│   ├── launch.json             ← permet au directeur d'ouvrir le tableau de bord dans l'app
│   ├── hooks/
│   │   └── dashboard_event.py  ← envoie chaque événement (agent lancé/fini, attente d'aval…) au tableau de bord
│   ├── agents/                 ← les spécialistes actifs (16 dans le template)
│   │   ├── programmeur-gameplay.md
│   │   ├── level-designer.md
│   │   ├── ingenieur-outils.md
│   │   ├── scenariste.md
│   │   ├── traducteur.md
│   │   ├── marketing-social.md    (promo, captures, vidéos, réseaux)
│   │   ├── designer-ui.md
│   │   ├── artiste-vfx.md
│   │   ├── concept-artist.md      (OpenAI images)
│   │   ├── artiste-textures.md    (OpenAI images, procédural)
│   │   ├── animateur-2d.md        (SpriteFrames, Skeleton2D)
│   │   ├── modeleur-3d.md         (Meshy, Blender)
│   │   ├── sound-designer.md      (ElevenLabs : SFX + voix)
│   │   ├── compositeur.md         (Suno, ElevenLabs Music)
│   │   ├── testeur-qa.md          (Godot sans fenêtre, captures)
│   │   └── chercheur-web.md       (recherche web, docs publiques)
│   ├── agents-inactifs/        ← agents désactivés pour ce jeu (créé si besoin par setup/equipe.py)
│   └── skills/                 ← les commandes
│       ├── nouveau-jeu/        /nouveau-jeu
│       ├── nouvelle-feature/   /nouvelle-feature
│       ├── verifier/           /verifier
│       └── bilan/              /bilan
│
├── setup/
│   ├── setup.py                ← installation : check, install (winget), configure, git, doctor
│   ├── equipe.py               ← active ou désactive des agents
│   ├── versions.json           ← identifiants winget et versions fixées
│   └── check_keys.py           ← teste chaque clé API avec un appel gratuit
│
├── tools/                      ← scripts lancés par les agents (Python standard, aucune dépendance)
│   ├── common/studio.py        ← clés, HTTP, journal des générations, statuts (partagé)
│   ├── meshy.py                ← texte ou image → modèle .glb
│   ├── openai_images.py        ← concept art, textures, icônes
│   ├── elevenlabs.py           ← SFX, voix, musique
│   ├── suno.py                 ← musique (complété pendant l'installation)
│   ├── status.py               ← « je suis en cours / en attente / bloqué »
│   ├── langues.py              ← ajoute, retire ou change les langues du jeu
│   ├── verifier_textes.py      ← contrôle des textes et des traductions (textes en dur, oublis, périmés)
│   ├── import_inbox.py         ← range les fichiers déposés à la main dans inbox/
│   ├── procedural/             ← solution de secours gratuite
│   │   ├── sfx.py              (jump, coin, hit, explosion, laser, powerup, blip, step)
│   │   ├── music.py            (partition JSON → chiptune en boucle)
│   │   └── texture.py          (noise, stone, grass, wood, bricks, checker, gradient ; tileable)
│   └── godot/
│       ├── check_project.py    ← import + lancement sans fenêtre + tests + captures, relevé des erreurs
│       └── record.py           ← vidéo d'une scène (Movie Maker de Godot, puis MP4/GIF avec ffmpeg)
│
├── dashboard/
│   ├── server.py               ← serveur local (http://localhost:8765), aussi --summary et --check
│   └── static/                 ← la page (index.html, app.js, style.css, img/ : silhouettes)
│
├── docs/                       ← mémoire partagée du studio
│   ├── GDD.md                  ← document de conception
│   ├── direction-artistique.md ← style, palette, blocs de prompts communs
│   ├── conventions.md          ← nommage, propriétaires des dossiers, règles Git
│   ├── decisions.md            ← journal des décisions
│   ├── scenario/               ← univers, personnages, intrigue (scenariste)
│   ├── traduction/             ← glossaire et notes par langue (traducteur)
│   ├── niveaux/                ← un document par niveau (level-designer)
│   └── taches/                 ← une fiche par tâche confiée à un agent (+ _MODELE.md)
│
├── logs/
│   ├── generations.jsonl       ← chaque génération : outil, agent, prompt, fichier, crédits      [commité]
│   └── runtime/                ← statuts en direct, événements, journaux Godot                  [ignoré]
│
├── inbox/                      ← dépôts manuels (export Suno, assets CC0…)                       [ignoré]
├── art/concept/                ← concept art : hors du jeu, Godot ne l'importe pas               [LFS]
├── marketing/                  ← textes promo, captures, vidéos, visuels, publications réseaux   [LFS pour les médias]
│
└── game/                       ← LE PROJET GODOT
    ├── project.godot           ← nom et scène principale réglés à l'installation
    ├── default_bus_layout.tres ← bus audio Musique, SFX, Voix
    ├── icon.svg
    ├── scenes/                 ← main_3d.tscn, main_2d.tscn ; levels/ (level-designer)
    ├── scripts/                ← code GDScript
    ├── dialogues/              ← structure des dialogues en JSON : qui parle, choix, voix (scenariste)
    ├── marketing/              ← mises en scène pour les captures et les vidéos (marketing-social)
    ├── textes/                 ← source/ (scenariste) et traductions/<langue>/ (traducteur), en CSV
    ├── shaders/  vfx/  ui/
    ├── assets/                 ← models/, textures/, animations/, audio/{sfx,voice,music}/, fonts/            [LFS]
    ├── addons/studio_tools/    ← plugin du studio (menu « ouvrir le tableau de bord ») + qa/screenshot.gd
    └── tests/                  ← run_tests.gd, test_base.gd, test_*.gd
```

### Quatre choix de conception

- **Le concept art est hors de `game/`** : sinon Godot importerait des images qui ne servent pas au jeu.
- **Chaque texte n'existe qu'à un endroit** : les dialogues JSON ne contiennent que des clés, les textes sont dans les CSV de `game/textes/`.
- **`logs/generations.jsonl` est commité** : c'est à la fois le journal des crédits et la traçabilité des assets.
- **Tout est en Python standard** (pas de PowerShell avancé, aucune dépendance pip) : ça marche aussi sur les PC
  d'entreprise qui bloquent les scripts PowerShell, et sur un poste fraîchement installé.

---

## Faire évoluer le template

Les dépôts de jeux n'ont pas d'historique commun avec le template : on ne peut ni fusionner, ni ouvrir une pull request
de l'un vers l'autre. Les améliorations se **recopient à la main**, dans les deux sens.

- **Du jeu vers le template** : tu as amélioré un agent ou un outil ? Recopie les fichiers concernés ici, puis commite et
  pousse sur `main`. Seul ce qui est poussé sur `main` se retrouve dans les prochains jeux.
- **Du template vers un jeu** : recopie les fichiers voulus dans le dépôt du jeu, sur une branche, puis lance `/verifier`.
- **À recopier** : les fichiers du studio (`.claude/`, `tools/`, `setup/`, `dashboard/`, `CLAUDE.md`, `INSTALL.md`).
- **À ne jamais mettre dans le template** : `studio.config.json`, `.env`, le contenu de `docs/` rempli pour un jeu,
  les assets et `logs/generations.jsonl`.
- **Pas de fichier Git LFS dans le template** : GitHub ne le permet pas. Les images du tableau de bord sont donc exclues
  de LFS dans `.gitattributes` ; fais de même si tu ajoutes un autre binaire ici. Les jeux, eux, peuvent utiliser LFS normalement.

Idées pour la suite : version Mac/Linux, export automatique du jeu, cockpit complet avec le Claude Agent SDK.

---

## En cas de souci

| Problème | Piste |
|---|---|
| Le tableau de bord ne répond pas | `python dashboard/server.py` dans un terminal, puis http://localhost:8765 |
| Le tableau de bord affiche un autre jeu | Tous les jeux utilisent le port 8765 : ferme l'autre, ou change `dashboard.port` dans `studio.config.json` |
| Git signale « dubious ownership » | Le dossier est sur un disque exFAT. Place le jeu sur un disque NTFS (souvent `C:`), ou déclare son dossier sûr : `git config --global --add safe.directory 'D:/Projets/mon-jeu'` |
| Le tableau de bord ne bouge pas | Les hooks utilisent la commande `python` : vérifie `python --version`. Erreurs éventuelles dans `logs/runtime/hook_errors.log`. Redémarre l'app après une installation de Python. |
| « Godot introuvable » | `python setup/setup.py check`, puis `python setup/setup.py configure --name "..."` pour enregistrer le chemin |
| Une API renvoie une erreur 400/404 | L'API a peut-être changé : demande au directeur de faire vérifier la doc par `chercheur-web` et corriger le script par `ingenieur-outils` |
| « Clé absente » | Renseigne-la dans `.env`, puis `python setup/check_keys.py` |
| Une clé a fuité (collée dans une conversation…) | Révoque-la sur le site du service et crée-en une nouvelle |
