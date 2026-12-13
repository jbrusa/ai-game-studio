"""Enregistre une vidéo d'une scène Godot (mode « Movie Maker » : image par image, rendu parfait).

  python tools/godot/record.py --scene res://marketing/bande_annonce.tscn --seconds 20 --out marketing/videos/bande_annonce.mp4
         [--fps 60] [--size 1920x1080] [--agent marketing-social] [--force]

Formats de sortie : .avi (toujours possible), .mp4 et .gif (nécessitent ffmpeg : paths.ffmpeg dans studio.config.json,
ou ffmpeg dans le PATH ; installation : python setup/setup.py install --packages ffmpeg).
L'enregistrement ouvre une fenêtre Godot le temps du rendu.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import ROOT, StudioError, load_config, log_generation, out_path, rel, result, run_main  # noqa: E402
from check_project import GAME, find_godot  # noqa: E402


def find_ffmpeg():
    p = load_config().get("paths", {}).get("ffmpeg")
    if p and Path(p).exists():
        return p
    return shutil.which("ffmpeg")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene", required=True)
    ap.add_argument("--seconds", type=float, default=10)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--out", required=True)
    ap.add_argument("--agent", default="marketing-social")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    godot = find_godot()
    if not godot:
        raise StudioError("Godot introuvable (voir INSTALL.md).")
    out = out_path(a.out, a.force)
    ext = out.suffix.lower()
    ffmpeg = find_ffmpeg()
    if ext in (".mp4", ".gif") and not ffmpeg:
        print("ffmpeg introuvable : la vidéo sera enregistrée en .avi.")
        out = out.with_suffix(".avi")
        ext = ".avi"
    raw = out if ext == ".avi" else out.with_suffix(".tmp.avi")
    frames = int(a.seconds * a.fps)
    w, h = a.size.lower().split("x")

    cmd = [godot, "--path", str(GAME), "--write-movie", str(raw), "--fixed-fps", str(a.fps),
           "--quit-after", str(frames), "--resolution", f"{w}x{h}", a.scene]
    print(f"Enregistrement de {a.scene} : {a.seconds} s à {a.fps} images/s ({frames} images)…", flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
    (ROOT / "logs" / "runtime").mkdir(parents=True, exist_ok=True)
    (ROOT / "logs" / "runtime" / "godot_record.log").write_text(r.stdout + "\n" + r.stderr, encoding="utf-8")
    if not raw.exists():
        raise StudioError("Godot n'a pas produit de vidéo : voir logs/runtime/godot_record.log")

    if ext == ".mp4":
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(raw), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "18", "-preset", "slow", "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
        raw.unlink()
    elif ext == ".gif":
        palette = out.with_suffix(".palette.png")
        vf = f"fps=15,scale={min(int(w), 720)}:-1:flags=lanczos"
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(raw), "-vf", vf + ",palettegen", str(palette)], check=True)
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(raw), "-i", str(palette),
                        "-lavfi", vf + "[x];[x][1:v]paletteuse", str(out)], check=True)
        palette.unlink()
        raw.unlink()

    log_generation("godot", a.agent, "video", f"scene={a.scene} {a.seconds}s {a.fps}fps {a.size}", [out], {})
    size = out.stat().st_size // 1024
    print(f"Vidéo : {rel(out)}  ({size} Ko)")
    result({"ok": True, "files": [rel(out)], "seconds": a.seconds})


if __name__ == "__main__":
    run_main(main)
