---
name: bilan
description: Fait le bilan du studio - avancement du plan de production, tokens utilisés par agent, crédits API dépensés par outil et soldes, branches en cours. À utiliser quand l'utilisateur tape /bilan ou demande où en est le projet ou combien il a dépensé.
---

# /bilan

1. `python dashboard/server.py --summary` : affiche tokens par agent, crédits par outil, événements récents (sans démarrer le serveur).
2. `python tools/meshy.py balance`, `python tools/elevenlabs.py balance` (seulement pour les outils actifs) : soldes réels.
3. `git branch --list`, `git log --oneline -10` : branches et derniers commits.
4. `docs/GDD.md`, section plan de production : fonctionnalités faites / en cours / à faire.
5. Présente un tableau concis : avancement, tokens (total et par agent), crédits (dépensés depuis le début + soldes),
   et une recommandation sur la suite (prochaine fonctionnalité, budget à prévoir).
   Rappelle que le tableau de bord en direct est sur http://localhost:8765.
