"""Modèles 3D avec l'API Meshy (https://docs.meshy.ai).

  Texte -> 3D (aperçu sans texture, puis affinage texturé) :
    python tools/meshy.py text --agent modeleur-3d --prompt "..." --out game/assets/models/props/coffre.glb
          [--preview-only] [--art-style realistic|sculpture] [--pbr] [--polycount 10000] [--negative "..."] [--force]
  Image -> 3D (à partir d'un concept) :
    python tools/meshy.py image --agent modeleur-3d --image art/concept/coffre_ref3d.png --out game/assets/models/props/coffre.glb
          [--pbr] [--polycount 10000] [--no-texture] [--force]
  Solde :
    python tools/meshy.py balance

Le coût réel en crédits est mesuré par la différence de solde avant/après.
Une miniature <nom>_thumb.png est téléchargée à côté du modèle.
Si l'API a changé (erreur 404/400 inattendue), vérifier https://docs.meshy.ai et adapter les constantes ci-dessous.
"""
import argparse, base64, mimetypes, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import (ROOT, StudioError, download, get_key, http_json, log_generation, out_path, poll, rel,
                           result, run_main, safe_status)

API = "https://api.meshy.ai"
TEXT_TO_3D = f"{API}/openapi/v2/text-to-3d"
IMAGE_TO_3D = f"{API}/openapi/v1/image-to-3d"
BALANCE = f"{API}/openapi/v1/balance"


def headers():
    return {"Authorization": f"Bearer {get_key('MESHY_API_KEY')}"}


def balance():
    try:
        return http_json("GET", BALANCE, headers()).get("balance")
    except StudioError:
        return None


def create(url, body):
    resp = http_json("POST", url, headers(), body)
    task = resp.get("result") or resp.get("id")
    if not task:
        raise StudioError(f"Réponse inattendue de Meshy : {resp}")
    return task


def wait(url, task, agent, label):
    def check():
        t = http_json("GET", f"{url}/{task}", headers())
        st = t.get("status")
        if st == "SUCCEEDED":
            return t
        if st in ("FAILED", "CANCELED", "EXPIRED"):
            raise StudioError(f"Tâche Meshy {task} : {st} {t.get('task_error') or ''}")
        return None

    def tick(sec):
        safe_status(agent, "attente", f"Meshy {label} en cours ({sec} s)…")
        print(f"  … {label} : {sec} s", flush=True)

    return poll(check, interval=10, timeout=1800, on_tick=tick)


def save(task, out: Path):
    urls = task.get("model_urls") or {}
    glb = urls.get("glb")
    if not glb:
        raise StudioError(f"Pas d'URL GLB dans la réponse : {list(urls)}")
    download(glb, out)
    thumb = None
    if task.get("thumbnail_url"):
        thumb = out.with_name(out.stem + "_thumb.png")
        try:
            download(task["thumbnail_url"], thumb)
        except StudioError:
            thumb = None
    return thumb


def image_data_uri(path: str) -> str:
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        raise StudioError(f"Image introuvable : {path}")
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("text")
    t.add_argument("--prompt", required=True)
    t.add_argument("--negative", default="")
    t.add_argument("--art-style", default="realistic")
    t.add_argument("--preview-only", action="store_true")
    i = sub.add_parser("image")
    i.add_argument("--image", required=True)
    i.add_argument("--no-texture", action="store_true")
    for p in (t, i):
        p.add_argument("--agent", default="")
        p.add_argument("--out", required=True)
        p.add_argument("--pbr", action="store_true")
        p.add_argument("--polycount", type=int, default=0)
        p.add_argument("--force", action="store_true")
    sub.add_parser("balance")
    a = ap.parse_args()

    if a.cmd == "balance":
        b = balance()
        if b is None:
            raise StudioError("Impossible de lire le solde Meshy (clé invalide ?)")
        print(f"Solde Meshy : {b} crédits")
        result({"ok": True, "balance": b})
        return

    out = out_path(a.out, a.force)
    before = balance()
    files = []

    if a.cmd == "text":
        body = {"mode": "preview", "prompt": a.prompt, "art_style": a.art_style, "should_remesh": True}
        if a.negative:
            body["negative_prompt"] = a.negative
        if a.polycount:
            body["target_polycount"] = a.polycount
        safe_status(a.agent, "attente", "Meshy : aperçu en cours…")
        preview_id = create(TEXT_TO_3D, body)
        task = wait(TEXT_TO_3D, preview_id, a.agent, "aperçu")
        meta = {"preview_task": preview_id, "art_style": a.art_style}
        if not a.preview_only:
            rbody = {"mode": "refine", "preview_task_id": preview_id}
            if a.pbr:
                rbody["enable_pbr"] = True
            refine_id = create(TEXT_TO_3D, rbody)
            task = wait(TEXT_TO_3D, refine_id, a.agent, "texturage")
            meta["refine_task"] = refine_id
        kind = "text_to_3d_preview" if a.preview_only else "text_to_3d"
        prompt = a.prompt
    else:
        body = {"image_url": image_data_uri(a.image), "should_remesh": True, "should_texture": not a.no_texture}
        if a.pbr:
            body["enable_pbr"] = True
        if a.polycount:
            body["target_polycount"] = a.polycount
        safe_status(a.agent, "attente", "Meshy : image → 3D en cours…")
        tid = create(IMAGE_TO_3D, body)
        task = wait(IMAGE_TO_3D, tid, a.agent, "image → 3D")
        meta = {"task": tid, "source_image": a.image}
        kind = "image_to_3d"
        prompt = f"[image] {a.image}"

    thumb = save(task, out)
    files = [out] + ([thumb] if thumb else [])
    after = balance()
    cost = {"meshy_credits": (before - after) if (before is not None and after is not None) else None,
            "meshy_balance_after": after}
    log_generation("meshy", a.agent, kind, prompt, files, cost, meta)
    safe_status(a.agent, "en_cours", f"Modèle prêt : {rel(out)}")
    print(f"Modèle : {rel(out)}" + (f"\nMiniature : {rel(thumb)}" if thumb else ""))
    print(f"Crédits utilisés : {cost['meshy_credits']}  (solde : {after})")
    result({"ok": True, "files": [rel(f) for f in files], "cost": cost})


if __name__ == "__main__":
    run_main(main)
