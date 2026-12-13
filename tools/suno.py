"""Musique avec l'API Suno (https://platform.suno.com) — SCRIPT À COMPLÉTER PENDANT L'INSTALLATION.

La documentation de l'API Suno n'est lisible qu'après connexion à platform.suno.com.
INSTALL.md, étape 7 : le directeur ouvre la doc dans le navigateur intégré (l'utilisateur se connecte),
puis complète ce script en suivant le modèle de tools/elevenlabs.py.

Interface à respecter une fois complété :
  python tools/suno.py generate --agent compositeur --prompt "..." [--instrumental] [--length 120] --out game/assets/audio/music/x.mp3 [--force]
  python tools/suno.py balance

TODO (à remplir d'après la documentation) :
  - API / endpoints : génération, suivi de tâche (probablement asynchrone : création -> polling), solde/crédits
  - authentification : nom de l'en-tête et format (ex. Authorization: Bearer <SUNO_API_KEY>)
  - paramètres : prompt/style, instrumental, durée, modèle
  - format de sortie et téléchargement
  - coût : mesurer le solde avant/après comme dans meshy.py, et journaliser avec log_generation("suno", ...)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import fail

SUNO_STUB = True  # retirer cette ligne une fois le script complété

if __name__ == "__main__":
    if SUNO_STUB:
        fail("tools/suno.py n'est pas encore configuré : suivre INSTALL.md, étape 7 (lecture de la doc Suno). "
             "En attendant : ElevenLabs Music, générateur procédural, ou dépôt manuel dans inbox/.")
