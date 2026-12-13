---
name: nouvelle-feature
description: Produit une fonctionnalité de bout en bout - branche Git, fiches de tâches, délégation aux sous-agents en parallèle, assemblage, QA, commit et fusion. À utiliser quand l'utilisateur demande d'ajouter une fonctionnalité, un niveau, un ennemi, un écran... ou tape /nouvelle-feature.
---

# /nouvelle-feature — production d'une fonctionnalité

## 1. Cadrer
- Identifie la fonctionnalité (argument de la commande, ou prochaine du plan dans `docs/GDD.md`).
- Écris en 5 lignes max : objectif, ce qui sera jouable/visible à la fin, critères d'acceptation.
- Choisis parmi les agents **actifs** (`.claude/agents/`). S'il en faut un désactivé, propose de l'activer (`CLAUDE.md`, « Équipe active »).
- Liste les agents impliqués et le **budget de crédits** par outil. Si le total dépasse `budget.confirm_above`, demande l'accord.

## 2. Branche
`git switch -c feature/<nom>` depuis `main` à jour (si l'arbre de travail n'est pas propre, montre-le à l'utilisateur et demande quoi faire).

## 3. Fiches de tâches
Une fiche par agent dans `docs/taches/` (modèle `_MODELE.md`). Chaque fiche se suffit à elle-même : l'agent n'a pas ta conversation.
Précise les **noms de fichiers attendus** pour que l'assemblage soit prévisible.

## 4. Délégation
- Vague 1 (dépendances amont) : ex. `concept-artist`, `scenariste`.
- Vague 1 bis : `level-designer` pour le plan et le greybox si la fonctionnalité touche un niveau.
- Vague 2 en **parallèle** (un seul message, plusieurs appels d'agents) : code, 3D, textures, son, musique, UI, VFX.
- En 2D, `animateur-2d` passe après `artiste-textures` : il anime ses images.
- **Textes** : rassemble les clés demandées dans les rapports, fais-les ajouter aux textes source, puis lance `traducteur` **automatiquement**
  pour toutes les langues, en parallèle de la vague 3 (`CLAUDE.md`, « Textes et langues »).
- Vague 3 : `level-designer` habille le niveau avec les assets finaux.
- Mets ton propre statut à jour pour le tableau de bord :
  `python tools/status.py --agent directeur --state en_cours --msg "feature/<nom> : vague 2 lancée"`
- À chaque rapport : colle-le en bas de la fiche. `BLOQUÉ` → débloque (info, autre agent, ou question à l'utilisateur), puis relance.

## 5. Assemblage (toi)
Scènes dans `game/scenes/`, actions d'entrée dans `project.godot`, bus audio, matériaux. Respecte les instructions
« À FAIRE PAR LE DIRECTEUR » des rapports.

Textes : `python tools/godot/check_project.py` (import), puis `python tools/langues.py sync`, puis `python tools/verifier_textes.py` sans erreur.

## 6. QA
Lance `testeur-qa` avec la liste des critères d'acceptation. En cas d'`ÉCHEC`, renvoie chaque problème à l'agent propriétaire,
puis repasse la QA. Maximum 3 boucles, ensuite explique la situation à l'utilisateur.

## 7. Revue du directeur
La QA dit si ça **fonctionne** ; la revue dit si c'est **le bon jeu**. Relis `docs/GDD.md` et `docs/direction-artistique.md`, regarde
les captures (outil Read), puis réponds par écrit, point par point :
- **Design** : quels piliers sont servis ? La fonctionnalité fait-elle ce que le cadrage (étape 1) promettait, sans ajout inutile ?
- **Direction artistique** : palette, formes, niveau de détail et interface sont-ils cohérents entre eux et avec la piste choisie ?
  Pour le son et la musique, que tu ne peux pas écouter, vérifie les prompts, les durées et les réglages, et demande à l'utilisateur d'écouter.
- **Textes** : ton des personnages respecté, lisibilité dans chaque langue (textes coupés, caractères manquants).
  Si l'utilisateur change un texte, il est retraduit avant la fusion.

Un écart : corrige-le avec l'agent concerné et repasse la QA (2 boucles au maximum), ou explique à l'utilisateur pourquoi tu proposes de l'accepter.

Donne ensuite à l'utilisateur :
- ton verdict en quelques lignes, défauts compris ;
- **2 à 4 choses précises à essayer lui-même** : comment lancer la scène, les contrôles, et la question à se poser
  (« le saut te paraît-il trop lourd ? », « as-tu compris où aller ? »).

Attends son retour **avant de fusionner**, même en mode de commit `auto`. Note ses décisions de design dans `docs/decisions.md`,
et les nouveaux réglages dans le GDD.

## 8. Commit et fusion
- Commits par domaine si c'est lisible (`[code] …`, `[audio] …`), sinon un commit `[assemblage] …`. Selon `git.commit_mode`.
- Après le retour de l'utilisateur (étape 7) et avec son accord : `git switch main && git merge --no-ff feature/<nom>`. Si `git.remote` = `github` : push et proposition de pull request plutôt que fusion locale.
- Mets à jour `docs/GDD.md` (plan : fonctionnalité faite) et `docs/decisions.md`. Statut directeur → `termine`.
