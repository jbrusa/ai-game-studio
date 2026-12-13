"""Teste les clés API de .env avec des appels GRATUITS (aucun crédit consommé).

  python setup/check_keys.py

N'affiche jamais les clés : seulement OK / absente / refusée, et le solde quand l'API le donne.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common.studio import StudioError, get_key, http_json, load_config, result  # noqa: E402


def check_meshy():
    h = {"Authorization": f"Bearer {get_key('MESHY_API_KEY')}"}
    b = http_json("GET", "https://api.meshy.ai/openapi/v1/balance", h).get("balance")
    return f"solde : {b} crédits"


def check_elevenlabs():
    h = {"xi-api-key": get_key("ELEVENLABS_API_KEY")}
    try:
        s = http_json("GET", "https://api.elevenlabs.io/v1/user/subscription", h)
        return f"offre {s.get('tier')} : {s.get('character_count')} / {s.get('character_limit')} crédits utilisés"
    except StudioError as e:
        if "401" in str(e) and "permission" in str(e).lower():
            http_json("GET", "https://api.elevenlabs.io/v1/voices", h)
            return "clé valide, mais sans la permission « User read » : le solde ne pourra pas être affiché"
        raise


def check_openai():
    h = {"Authorization": f"Bearer {get_key('OPENAI_API_KEY')}"}
    models = [m.get("id") for m in http_json("GET", "https://api.openai.com/v1/models", h).get("data", [])]
    want = load_config().get("models", {}).get("openai_image_model", "gpt-image-1")
    has = want in models
    return f"clé valide ; modèle {want} {'disponible' if has else 'NON listé (vérifier la vérification du compte ou changer models.openai_image_model)'}"


def check_suno():
    get_key("SUNO_API_KEY")
    src = (Path(__file__).resolve().parents[1] / "tools" / "suno.py").read_text(encoding="utf-8")
    if "\nSUNO_STUB = True" in src:
        return "clé présente ; tools/suno.py pas encore complété (INSTALL.md, étape 7), test impossible pour l'instant"
    # TODO (étape 7) : remplacer par un appel gratuit de l'API Suno (solde/crédits).
    return "clé présente (test à compléter dans setup/check_keys.py)"


CHECKS = {
    "meshy": ("MESHY_API_KEY", check_meshy),
    "elevenlabs": ("ELEVENLABS_API_KEY", check_elevenlabs),
    "openai_images": ("OPENAI_API_KEY", check_openai),
    "suno": ("SUNO_API_KEY", check_suno),
}


def main():
    enabled = load_config().get("external_tools", {})
    out = {}
    for tool, (key, fn) in CHECKS.items():
        active = enabled.get(tool, False)
        present = bool(get_key(key, required=False))
        if not present:
            status, detail = ("ABSENTE" if active else "non utilisée"), ("à renseigner dans .env" if active else "")
        else:
            try:
                status, detail = "OK", fn()
            except StudioError as e:
                msg = str(e)
                status = "REFUSÉE" if any(c in msg for c in ("401", "403")) else "ERREUR"
                detail = msg[:300]
        out[tool] = {"active": active, "status": status, "detail": detail}
        print(f"{tool:<14} {status:<13} {detail}")
    ok = all(v["status"] == "OK" for v in out.values() if v["active"])
    result({"ok": ok, "tools": out})


if __name__ == "__main__":
    main()
