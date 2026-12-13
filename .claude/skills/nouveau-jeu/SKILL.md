---
name: nouveau-jeu
description: Démarre un nouveau jeu dans le studio - transforme l'idée de l'utilisateur en GDD, direction artistique et plan de production. À utiliser quand l'utilisateur décrit une idée de jeu ou tape /nouveau-jeu.
---

# /nouveau-jeu — de l'idée au plan de production

Tu es le directeur (voir `CLAUDE.md`). Objectif : sortir de cette commande avec un **GDD rempli**,
une **direction artistique validée** et un **plan de production** découpé en fonctionnalités.

## 1. Comprendre l'idée
- Si l'utilisateur a déjà décrit son idée (ou si `project.description` est rempli dans `studio.config.json`), pars de là. Sinon demande-lui de la décrire librement.
- Pose ensuite **au maximum 6 questions** (outil de questions) sur ce qui manque vraiment : genre et références
  de *sensation* (pas de copie d'un jeu existant), boucle de jeu principale, caméra, plateforme cible (PC, manette ?),
  durée/taille visée (prototype d'un niveau ? jeu complet ?), ambiance.
- Recommande de commencer **petit** : une « tranche verticale » (un niveau jouable, complet) avant de tout produire.

## 2. GDD
Remplis `docs/GDD.md` (garde la structure du modèle). Sois concret : chiffres de réglage initiaux, liste des
écrans, liste des assets par catégorie. Montre un résumé à l'utilisateur et intègre ses retours.

## 2 bis. Histoire
Si le jeu a une histoire ou des personnages et que `scenariste` est actif : délègue à `scenariste` (fiche de tâche) 2 ou 3 pistes narratives courtes
(`docs/scenario/pistes.md`), en parallèle du concept art. Fais choisir l'utilisateur, puis fais écrire la bible
(`docs/scenario/bible.md`) et le synopsis. Reporte l'essentiel dans le GDD.

## 3. Direction artistique
- Délègue à `concept-artist` (fiche de tâche) : 2 ou 3 pistes de style en qualité basse, avec un bloc de prompt de base par piste.
  Si `concept-artist` est désactivé ou OpenAI images inactif, rédige toi-même 2 ou 3 pistes en texte.
- Montre les images à l'utilisateur (chemins + description) et fais-le **choisir**.
- Remplis `docs/direction-artistique.md` avec la piste retenue : style, palette (hex), formes, éclairage,
  **blocs de prompts de base** (image, 3D, SFX, musique), budget polygones/textures, ton sonore.

## 4. Plan de production
Dans `docs/GDD.md`, section « Plan de production » : la liste ordonnée des fonctionnalités
(`feature/<nom>`), chacune avec les agents impliqués et une estimation de crédits.
Si `marketing-social` est actif, prévois plus tard une fonctionnalité `feature/kit-presse` (pitch, captures, bande-annonce).
Première fonctionnalité conseillée : `feature/prototype-boucle` (la boucle de jeu jouable avec des formes simples
et des sons procéduraux, sans crédits).

**Équipe** : `python setup/equipe.py list`. N'utilise que les agents actifs. Si le GDD a changé les besoins (un agent désactivé
devient utile, ou l'inverse), propose le changement à l'utilisateur et applique-le après son accord (`CLAUDE.md`, « Équipe active »).

## 5. Estimation et validation
Présente le plan et une **estimation globale des crédits** par outil. Attends l'accord de l'utilisateur.

## 6. Commit
Sur `main` : `[docs] GDD, direction artistique et plan de production` (selon `git.commit_mode`).
Ajoute les décisions clés dans `docs/decisions.md`. Propose ensuite de lancer `/nouvelle-feature` sur la première fonctionnalité.
