"""Intègre au projet un fichier déposé à la main dans inbox/ (export Suno manuel, asset CC0, musique sous licence…).

  python tools/import_inbox.py --list
  python tools/import_inbox.py --move inbox/theme.mp3 --to game/assets/audio/music/theme_principal.mp3
         --agent compositeur --source "suno-manuel" [--prompt "prompt utilisé"] [--license "CC0"] [--force]

Le fichier est déplacé et une ligne est ajoutée à logs/generations.jsonl (traçabilité).
"""
import argparse, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import ROOT, StudioError, log_generation, out_path, rel, result, run_main

INBOX = ROOT / "inbox"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--move")
    ap.add_argument("--to")
    ap.add_argument("--agent", default="directeur")
    ap.add_argument("--source", default="manuel")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--license", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.list or not a.move:
        files = [p for p in INBOX.rglob("*") if p.is_file() and p.name != "README.md"] if INBOX.exists() else []
        for p in files:
            print(f"{rel(p)}  ({p.stat().st_size // 1024} Ko)")
        if not files:
            print("inbox/ est vide.")
        result({"ok": True, "files": [rel(p) for p in files]})
        return
    if not a.to:
        ap.error("--to est obligatoire avec --move")
    src = Path(a.move)
    src = src if src.is_absolute() else ROOT / src
    if not src.exists():
        raise StudioError(f"Fichier introuvable : {a.move}")
    dst = out_path(a.to, a.force)
    shutil.move(str(src), str(dst))
    log_generation(a.source, a.agent, "import_manuel", a.prompt, [dst], {}, {"license": a.license, "original_name": src.name})
    print(f"Importé : {rel(dst)}")
    result({"ok": True, "files": [rel(dst)]})


if __name__ == "__main__":
    run_main(main)
