"""Génération d'images avec l'API OpenAI (« ChatGPT images »).

  python tools/openai_images.py --agent concept-artist --prompt "..." --out art/concept/heros.png
        [--size 1024x1024|1536x1024|1024x1536|auto] [--quality low|medium|high|auto]
        [--transparent] [--n 1] [--model gpt-image-1] [--force]
  python tools/openai_images.py --check        (vérifie la clé, gratuit)

Avec --n > 1, les fichiers sont suffixés _1, _2...
Le modèle par défaut vient de studio.config.json -> models.openai_image_model.
Coût : estimé à partir des tokens renvoyés par l'API et de studio.config.json -> pricing.
"""
import argparse, base64, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import (StudioError, get_key, http_json, load_config, log_generation, out_path, rel, result,
                           run_main, safe_status)

API = "https://api.openai.com/v1"


def headers():
    return {"Authorization": f"Bearer {get_key('OPENAI_API_KEY')}"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", default="")
    ap.add_argument("--prompt")
    ap.add_argument("--out")
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--quality", default="medium")
    ap.add_argument("--transparent", action="store_true")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--model")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    if a.check:
        http_json("GET", f"{API}/models", headers())
        result({"ok": True, "message": "Clé OpenAI valide"})
        return
    if not (a.prompt and a.out):
        ap.error("--prompt et --out sont obligatoires")

    cfg = load_config()
    model = a.model or cfg.get("models", {}).get("openai_image_model", "gpt-image-1")
    outs = []
    base = Path(a.out)
    for i in range(a.n):
        p = base if a.n == 1 else base.with_name(f"{base.stem}_{i + 1}{base.suffix}")
        outs.append(out_path(str(p), a.force))

    body = {"model": model, "prompt": a.prompt, "size": a.size, "quality": a.quality, "n": a.n}
    if a.transparent:
        body["background"] = "transparent"
        body["output_format"] = "png"

    safe_status(a.agent, "attente", f"OpenAI images : génération de {a.n} image(s)…")
    resp = http_json("POST", f"{API}/images/generations", headers(), body, timeout=300)
    data = resp.get("data") or []
    if not data:
        raise StudioError(f"Aucune image renvoyée : {str(resp)[:400]}")
    for item, p in zip(data, outs):
        if item.get("b64_json"):
            p.write_bytes(base64.b64decode(item["b64_json"]))
        elif item.get("url"):
            from common.studio import download
            download(item["url"], p)

    usage = resp.get("usage") or {}
    pr = cfg.get("pricing", {})
    usd = (usage.get("input_tokens", 0) * pr.get("openai_usd_per_1m_input_tokens", 10.0)
           + usage.get("output_tokens", 0) * pr.get("openai_usd_per_1m_output_tokens", 40.0)) / 1e6
    cost = {"openai_usd_est": round(usd, 4), "openai_tokens": usage.get("total_tokens")}
    log_generation("openai_images", a.agent, "image", a.prompt, outs, cost,
                   {"model": model, "size": a.size, "quality": a.quality, "n": a.n, "transparent": a.transparent})
    safe_status(a.agent, "en_cours", f"Image(s) générée(s) : {', '.join(rel(p) for p in outs)}")
    for p in outs:
        print(f"Image : {rel(p)}")
    result({"ok": True, "files": [rel(p) for p in outs], "cost": cost})


if __name__ == "__main__":
    run_main(main)
