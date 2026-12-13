"""Contrôle qualité du projet Godot (utilisé par testeur-qa et les autres agents).

  python tools/godot/check_project.py
      -> import des assets + lancement de la scène principale sans fenêtre, relevé des erreurs
  python tools/godot/check_project.py --tests
      -> + tests automatiques (game/tests/test_*.gd)
  python tools/godot/check_project.py --screenshot res://scenes/main_3d.tscn --out logs/runtime/capture.png [--frames 30]
      -> capture d'écran d'une scène (ouvre brièvement une fenêtre : le rendu en a besoin)
  Options : --seconds 5 (durée du lancement), --skip-import

Fin : ligne "RESULT_JSON: {...}". Code de sortie 1 si des erreurs sont trouvées.
Journaux complets : logs/runtime/godot_<étape>.log
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / "game"
RUNTIME = ROOT / "logs" / "runtime"

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

ERR = re.compile(r"(SCRIPT ERROR|^\s*ERROR|Parse Error|Failed to load|Cannot open file|Invalid call|Attempt to call)")


def find_godot():
    cfg = ROOT / "studio.config.json"
    if cfg.exists():
        p = json.loads(cfg.read_text(encoding="utf-8-sig")).get("paths", {}).get("godot")
        if p and Path(p).exists():
            return p
    for n in ("godot_console", "godot", "godot4"):
        p = shutil.which(n)
        if p:
            return p
    return None


def run_godot(godot, args, timeout, name):
    RUNTIME.mkdir(parents=True, exist_ok=True)
    log = RUNTIME / f"godot_{name}.log"
    try:
        r = subprocess.run([godot, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout)
        text, code, timed_out = r.stdout + "\n" + r.stderr, r.returncode, False
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = e.stderr.decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        text, code, timed_out = out + "\n" + err, -1, True
    log.write_text(text, encoding="utf-8")
    errors = [l.strip() for l in text.splitlines() if ERR.search(l) and "GDScript backtrace" not in l]
    warnings = [l for l in text.splitlines() if l.startswith("WARNING")]
    return {"code": code, "timed_out": timed_out, "text": text, "errors": errors, "warnings": len(warnings)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tests", action="store_true")
    ap.add_argument("--screenshot", default="")
    ap.add_argument("--out", default="logs/runtime/capture.png")
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--seconds", type=int, default=5)
    ap.add_argument("--skip-import", action="store_true")
    a = ap.parse_args()

    godot = find_godot()
    if not godot:
        print("Godot introuvable. Lance l'installation (INSTALL.md) ou renseigne paths.godot dans studio.config.json.")
        print("RESULT_JSON: " + json.dumps({"ok": False, "error": "godot_introuvable"}))
        sys.exit(1)
    version = subprocess.run([godot, "--version"], capture_output=True, text=True).stdout.strip()
    print(f"Godot : {version}")
    report = {"ok": True, "godot": version, "steps": []}

    def add(step, r, **extra):
        report["steps"].append({"step": step, "exit_code": r["code"], "timed_out": r["timed_out"],
                                "errors": r["errors"][:50], "warnings": r["warnings"], **extra})
        if r["errors"] or r["timed_out"]:
            report["ok"] = False

    if not a.skip_import:
        print("1/3 Import des assets…", flush=True)
        add("import", run_godot(godot, ["--headless", "--path", str(GAME), "--editor", "--quit"], 900, "import"))

    print(f"2/3 Lancement de la scène principale ({a.seconds} s)…", flush=True)
    add("run", run_godot(godot, ["--headless", "--path", str(GAME), "--quit-after", str(max(60, a.seconds * 60))],
                         a.seconds + 90, "run"))

    if a.tests:
        print("3/3 Tests automatiques…", flush=True)
        r = run_godot(godot, ["--headless", "--path", str(GAME), "--script", "res://tests/run_tests.gd"], 300, "tests")
        lines = r["text"].splitlines()
        summary = next((l for l in reversed(lines) if l.startswith("TESTS:")), "aucun résumé (le lanceur a-t-il planté ?)")
        fails = [l.strip() for l in lines if "ÉCHEC" in l or "ECHEC chargement" in l]
        add("tests", r, summary=summary, failures=fails)
        if r["code"] != 0 or not summary.startswith("TESTS:"):
            report["ok"] = False
        for l in lines:
            if l.strip().startswith(("ok ", "ÉCHEC", "TESTS:")):
                print("   " + l.strip())

    if a.screenshot:
        out = Path(a.out)
        out = out if out.is_absolute() else ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists():
            out.unlink()
        print(f"Capture de {a.screenshot}…", flush=True)
        r = run_godot(godot, ["--path", str(GAME), "--script", "res://addons/studio_tools/qa/screenshot.gd", "--",
                              f"--scene={a.screenshot}", f"--out={out.as_posix()}", f"--frames={a.frames}"], 120, "screenshot")
        ok = out.exists()
        add("screenshot", r, scene=a.screenshot, file=str(out.relative_to(ROOT)) if ok else None, shot_ok=ok)
        if not ok:
            report["ok"] = False

    print()
    for s in report["steps"]:
        print(f"[{s['step']}] {len(s['errors'])} erreur(s)" + (" — délai dépassé, Godot arrêté" if s["timed_out"] else ""))
        for e in s["errors"][:20]:
            print("   " + e)
        if s.get("summary"):
            print("   " + s["summary"])
        if s["step"] == "screenshot":
            print("   capture : " + (s["file"] or "ÉCHEC"))
    print("QA technique : OK" if report["ok"] else "QA technique : PROBLÈMES TROUVÉS")
    print("RESULT_JSON: " + json.dumps(report, ensure_ascii=False))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
