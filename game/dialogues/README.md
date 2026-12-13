# Dialogues

Écrits par l'agent `scenariste`, lus par le code. Un fichier JSON par scène :

```json
{
  "scene": "forge_intro",
  "lignes": [
    {"cle": "DLG_FORGERON_INTRO_01", "perso": "forgeron", "note": "ton bourru mais bienveillant", "voix": true},
    {"cle": "DLG_FORGERON_INTRO_02", "perso": "forgeron",
     "choix": [{"cle": "DLG_HEROS_REPONSE_A", "suite": "fin"}]}
  ]
}
```

- **Les textes ne sont pas ici** : `cle` renvoie à `game/textes/source/dialogues.csv` (langue principale) et à ses traductions.
  Chaque texte n'existe donc qu'à un seul endroit. Le code affiche `tr(ligne.cle)`.
- `note` : contexte pour le traducteur. `voix: true` : réplique à enregistrer par `sound-designer`.
- Les autres champs (`choix`, `suite`, `condition`…) sont décrits ici par le scénariste et le programmeur-gameplay.
