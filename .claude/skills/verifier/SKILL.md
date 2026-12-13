---
name: verifier
description: Passe QA complète du projet Godot - import, lancement, tests automatiques, captures, cohérence du journal des générations et état Git. À utiliser avant un commit ou une fusion, ou quand l'utilisateur tape /verifier.
---

# /verifier — passe QA complète

1. Délègue à `testeur-qa` : « Passe QA complète de la branche courante. Critères : le projet s'importe et se lance
   sans erreur, tous les tests passent, captures des scènes modifiées (liste : … d'après `git diff --stat main`),
   chaque nouvel asset a sa ligne dans `logs/generations.jsonl`. »
2. En parallèle, vérifie toi-même :
   - `python tools/verifier_textes.py` : aucun texte en dur, aucune traduction manquante ou périmée ;
   - `git status` : fichiers non suivis inattendus, `.env` absent de l'index (`git ls-files .env` doit être vide) ;
   - `git lfs ls-files` : les nouveaux binaires sont bien en LFS ;
   - `python tools/status.py --list` : aucun agent resté en `en_cours`/`bloque` par erreur (sinon remets-le à `termine`).
3. Synthèse à l'utilisateur : OK / problèmes, avec l'agent responsable de chaque correction.
