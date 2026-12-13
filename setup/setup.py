"""Installation du studio de jeu (Python standard, Windows d'abord).

  python setup/setup.py check
  python setup/setup.py install --packages git,gitlfs,godot,blender,gh
  python setup/setup.py configure --name "Mon Jeu" --dimension 3D --remote local --commit-mode validation --tone simple --tools meshy,elevenlabs
  python setup/setup.py git
  python setup/setup.py doctor

Chaque action se termine par une ligne "RESULT_JSON: {...}". Le script est relançable sans risque.
Prérequis : Python 3.9+. S'il manque, INSTALL.md explique la commande winget à lancer avant ce script.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Codes winget « déjà installé / rien à mettre à jour »
WINGET_OK = {0, -1978335189, -1978335135, 0x8A15002B - 2**32, 0x8A150061 - 2**32}


def result(obj):
    print("RESULT_JSON: " + json.dumps(obj, ensure_ascii=False))


def run(cmd: list[str], timeout: int = 60, cwd: Path | None = None) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, cwd=str(cwd) if cwd else None)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, str(e)


def refresh_path():
    """Recharge le PATH depuis le registre Windows (après une installation winget)."""
    if os.name != "nt":
        return
    try:
        import winreg
        parts = []
        for hive, sub in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                          (winreg.HKEY_CURRENT_USER, r"Environment")):
            try:
                with winreg.OpenKey(hive, sub) as k:
                    parts.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
            except OSError:
                pass
        links = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links"
        parts.append(str(links))
        os.environ["PATH"] = os.pathsep.join(p for p in parts if p) + os.pathsep + os.environ.get("PATH", "")
    except Exception:
        pass


def which(*names) -> str | None:
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def search_dirs() -> list[Path]:
    env = os.environ
    cands = [Path(env.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
             Path(env.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
             Path(env.get("LOCALAPPDATA", "")) / "Programs",
             Path(env.get("ProgramFiles", r"C:\Program Files")),
             Path(env.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
             Path.home() / "scoop" / "apps"]
    return [c for c in cands if str(c) not in ("", ".") and c.exists()]


def find_files(pattern: str, max_depth: int = 4) -> list[Path]:
    out = []
    for base in search_dirs():
        base_depth = len(base.parts)
        for dirpath, dirnames, filenames in os.walk(base):
            depth = len(Path(dirpath).parts) - base_depth
            if depth >= max_depth:
                dirnames[:] = []
            for f in filenames:
                if re.fullmatch(pattern, f, re.IGNORECASE):
                    out.append(Path(dirpath) / f)
    return out


def find_godot() -> dict:
    cands = [Path(p) for p in filter(None, [which("godot"), which("godot4"), which("godot_console")])]
    cands += [p for p in find_files(r"godot.*\.exe") if not re.search(r"mono|uninst", p.name, re.I)]
    cands = sorted(set(cands), key=lambda p: str(p), reverse=True)
    console = next((p for p in cands if "console" in p.name.lower()), None)
    editor = next((p for p in cands if "console" not in p.name.lower()), None)
    if editor and not console:
        g = editor.with_name(editor.stem + "_console.exe")
        console = g if g.exists() else editor
    if console and not editor:
        g = console.with_name(console.name.replace("_console", ""))
        editor = g if g.exists() else console
    return {"console": str(console) if console else None, "editor": str(editor) if editor else None}


def find_blender() -> str | None:
    p = which("blender")
    if p:
        return p
    base = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    if base.exists():
        found = sorted(base.glob("*/blender.exe"), reverse=True)
        if found:
            return str(found[0])
    return None


def status() -> dict:
    refresh_path()
    s = {}
    w = which("winget")
    s["winget"] = {"present": bool(w), "version": run([w, "--version"])[1] if w else None}
    g = which("git")
    s["git"] = {"present": bool(g), "version": run([g, "--version"])[1] if g else None}
    lfs = run([g, "lfs", "version"])[1] if g else ""
    s["gitlfs"] = {"present": "git-lfs" in (lfs or ""), "version": lfs if "git-lfs" in (lfs or "") else None}
    s["python"] = {"present": True, "version": sys.version.split()[0], "path": sys.executable}
    gd = find_godot()
    gv = run([gd["console"], "--version"], timeout=30)[1].splitlines()[-1] if gd["console"] else None
    s["godot"] = {"present": bool(gd["console"]), "version": gv, "console": gd["console"], "editor": gd["editor"]}
    b = find_blender()
    s["blender"] = {"present": bool(b), "path": b}
    ff = which("ffmpeg") or next((str(x) for x in find_files(r"ffmpeg\.exe", 6)), None)
    s["ffmpeg"] = {"present": bool(ff), "path": ff}
    gh = which("gh")
    s["gh"] = {"present": bool(gh), "version": run([gh, "--version"])[1].splitlines()[0] if gh else None}
    return s


def show(s: dict):
    print("\nLogiciel   Présent  Version / chemin")
    print("---------  -------  ----------------")
    for k, v in s.items():
        info = v.get("version") or v.get("path") or ""
        if k == "godot" and v.get("console"):
            info = f"{v.get('version')}  ({v['console']})"
        print(f"{k:<9}  {'oui' if v['present'] else 'NON':<7}  {info}")
    print()


def slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "mon-jeu"


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write_json(p: Path, obj: dict):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ actions

def act_check(_):
    s = status()
    show(s)
    result(s)


def act_install(a):
    pkgs = [p.strip().lower() for p in (a.packages or "").split(",") if p.strip()]
    if not pkgs:
        print("Aucun paquet demandé (--packages).")
        result({"ok": True, "results": []})
        return
    w = which("winget")
    if not w:
        print("winget est introuvable : installez « App Installer » depuis le Microsoft Store.")
        result({"ok": False, "error": "winget_absent"})
        sys.exit(1)
    versions = read_json(HERE / "versions.json")["packages"]
    res = []
    for p in pkgs:
        d = versions.get(p)
        if not d:
            print(f"Paquet inconnu : {p}")
            res.append({"package": p, "ok": False, "error": "inconnu"})
            continue
        cmd = [w, "install", "--id", d["winget_id"], "-e", "--source", "winget",
               "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"]
        if d.get("version"):
            cmd += ["--version", d["version"]]
        if d.get("scope"):
            cmd += ["--scope", d["scope"]]
        print(f"=== Installation de {p} ({d['winget_id']}) ===", flush=True)
        r = subprocess.run(cmd)
        code = r.returncode if r.returncode < 2**31 else r.returncode - 2**32
        res.append({"package": p, "ok": code in WINGET_OK, "exit_code": code})
    s = status()
    show(s)
    result({"ok": all(r["ok"] for r in res), "results": res, "status": s})


def act_configure(a):
    if not a.name:
        print("Paramètre --name obligatoire.")
        result({"ok": False, "error": "nom_manquant"})
        sys.exit(1)
    cfg_path = ROOT / "studio.config.json"
    cfg = read_json(cfg_path if cfg_path.exists() else ROOT / "studio.config.example.json")
    slug = slugify(a.name)
    cfg["project"].update({"name": a.name, "slug": slug})
    if a.dimension:
        cfg["project"]["dimension"] = a.dimension
    if a.description is not None:
        cfg["project"]["description"] = a.description.strip()
    if a.languages:
        langs = list(dict.fromkeys(x.strip() for x in a.languages.split(",") if x.strip()))
        if any(not re.fullmatch(r"[a-z]{2,3}(_[A-Z][a-z]{3})?(_[A-Z]{2})?", x) for x in langs):
            print("Codes de langue attendus : fr, en, pt_BR, zh_CN…")
            result({"ok": False, "error": "langue_invalide"})
            sys.exit(1)
        if any((ROOT / "game" / "textes" / "source").glob("*.csv")) and langs[:1] != cfg["project"].get("languages", [])[:1]:
            print("Le jeu a déjà des textes : change la langue principale avec tools/langues.py principale.")
            result({"ok": False, "error": "langue_principale_verrouillee"})
            sys.exit(1)
        cfg["project"]["languages"] = langs
    cfg["project"]["created"] = cfg["project"].get("created") or date.today().isoformat()
    if a.remote:
        cfg["git"]["remote"] = a.remote
    if a.commit_mode:
        cfg["git"]["commit_mode"] = a.commit_mode
    if a.tone:
        cfg.setdefault("directeur", {})["ton"] = a.tone
    if a.tools is not None:
        chosen = {t.strip().lower() for t in a.tools.split(",") if t.strip()}
        for t in ("meshy", "elevenlabs", "openai_images", "suno"):
            cfg["external_tools"][t] = t in chosen
    s = status()
    cfg["paths"]["godot"] = s["godot"]["console"] or ""
    cfg["paths"]["godot_editor"] = s["godot"]["editor"] or ""
    cfg["paths"]["blender"] = s["blender"]["path"] or ""
    cfg["paths"]["python"] = sys.executable
    cfg["paths"]["ffmpeg"] = s["ffmpeg"]["path"] or ""
    write_json(cfg_path, cfg)

    pg = ROOT / "game" / "project.godot"
    txt = pg.read_text(encoding="utf-8")
    safe = a.name.replace('"', "'")
    txt = re.sub(r'config/name="[^"]*"', lambda m: f'config/name="{safe}"', txt)
    dim = cfg["project"]["dimension"].lower()
    txt = re.sub(r'run/main_scene="[^"]*"', f'run/main_scene="res://scenes/main_{dim}.tscn"', txt)
    pg.write_text(txt, encoding="utf-8")

    for md in (ROOT / "docs").rglob("*.md"):
        c = md.read_text(encoding="utf-8")
        if "{{PROJECT_NAME}}" in c:
            md.write_text(c.replace("{{PROJECT_NAME}}", a.name), encoding="utf-8")

    env_created = False
    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
        env_created = True
    (ROOT / "logs" / "runtime" / "status").mkdir(parents=True, exist_ok=True)
    print(f"Projet configuré : {a.name} ({slug}), {cfg['project']['dimension']}, "
          f"remote={cfg['git']['remote']}, commits={cfg['git']['commit_mode']}, "
          f"ton={cfg.get('directeur', {}).get('ton', 'simple')}")
    result({"ok": True, "slug": slug, "config": cfg, "env_created": env_created})


def act_git(_):
    g = which("git")
    if not g:
        result({"ok": False, "error": "git_absent"})
        sys.exit(1)
    created = False
    if not (ROOT / ".git").exists():
        code, out = run([g, "init", "-b", "main"], cwd=ROOT)
        if code != 0:
            run([g, "init"], cwd=ROOT)
            run([g, "checkout", "-b", "main"], cwd=ROOT)
        created = True
    run([g, "lfs", "install", "--local"], cwd=ROOT)
    name = run([g, "config", "user.name"], cwd=ROOT)[1]
    mail = run([g, "config", "user.email"], cwd=ROOT)[1]
    if not name or not mail:
        print("Git ne connaît pas ton nom et/ou ton e-mail (user.name / user.email).")
        result({"ok": False, "error": "identite_git_manquante", "repo_created": created})
        sys.exit(2)
    has_commit = run([g, "rev-parse", "--verify", "HEAD"], cwd=ROOT)[0] == 0
    if not has_commit:
        run([g, "add", "-A"], cwd=ROOT, timeout=300)
        code, out = run([g, "commit", "-m", "[setup] Installation du studio"], cwd=ROOT, timeout=300)
        if code != 0:
            print(out)
            result({"ok": False, "error": "commit_echoue", "detail": out[-800:]})
            sys.exit(1)
    # Dépôt créé depuis le template : il a déjà un commit, mais pas encore la configuration du jeu.
    # On ne commite que les fichiers écrits par « configure », et une seule fois (config pas encore suivie).
    config_commit = False
    if has_commit and (ROOT / "studio.config.json").exists() \
            and not run([g, "ls-files", "studio.config.json"], cwd=ROOT)[1]:
        files = ["studio.config.json", "game/project.godot", "docs", ".claude/agents"]
        if (ROOT / ".claude" / "agents-inactifs").exists():  # équipe choisie avec setup/equipe.py
            files.append(".claude/agents-inactifs")
        code, out = run([g, "add", "--", *files], cwd=ROOT, timeout=300)
        if code == 0:
            code, out = run([g, "commit", "-m", "[setup] Installation du studio", "--", *files], cwd=ROOT, timeout=300)
        if code != 0:
            print(out)
            result({"ok": False, "error": "commit_echoue", "detail": out[-800:]})
            sys.exit(1)
        config_commit = True
    origin_code, origin = run([g, "remote", "get-url", "origin"], cwd=ROOT)
    log = run([g, "log", "--oneline", "-3"], cwd=ROOT)[1]
    env_tracked = bool(run([g, "ls-files", ".env"], cwd=ROOT)[1])
    lfs_files = run([g, "lfs", "ls-files"], cwd=ROOT)[1]
    print(log)
    result({"ok": not env_tracked, "repo_created": created, "first_commit_done": not has_commit,
            "config_commit_done": config_commit, "origin": origin if origin_code == 0 else None,
            "env_tracked": env_tracked, "lfs_files": len(lfs_files.splitlines()) if lfs_files else 0, "log": log})


def act_doctor(_):
    s = status()
    show(s)
    cfg_path = ROOT / "studio.config.json"
    cfg = read_json(cfg_path) if cfg_path.exists() else None
    keys = {}
    envp = ROOT / ".env"
    if envp.exists():
        for line in envp.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"^\s*([A-Z0-9_]+)\s*=\s*(.*)$", line)
            if m:
                keys[m.group(1)] = bool(m.group(2).strip())  # présence seulement, jamais la valeur
    git_ok = (ROOT / ".git").exists()
    branch = run(["git", "branch", "--show-current"], cwd=ROOT)[1] if git_ok else None
    print(f"Config : {cfg['project']['name'] + ' / ' + cfg['project']['dimension'] if cfg else 'ABSENTE'}")
    print(f"Git    : {'dépôt présent, branche ' + str(branch) if git_ok else 'pas de dépôt'}")
    print("Clés   : " + ", ".join(f"{k}={'renseignée' if v else 'vide'}" for k, v in keys.items()))
    result({"status": s, "config_present": bool(cfg), "git": git_ok, "branch": branch, "keys_filled": keys})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    i = sub.add_parser("install")
    i.add_argument("--packages", default="")
    c = sub.add_parser("configure")
    c.add_argument("--name", required=True)
    c.add_argument("--dimension", choices=["2D", "3D"])
    c.add_argument("--description", help="court descriptif du jeu")
    c.add_argument("--languages", help="codes séparés par des virgules, langue source en premier : fr,en")
    c.add_argument("--remote", choices=["github", "local"])
    c.add_argument("--commit-mode", choices=["validation", "auto"])
    c.add_argument("--tone", choices=["simple", "detendu"], help="ton du directeur avec l'utilisateur")
    c.add_argument("--tools", help="liste séparée par des virgules : meshy,elevenlabs,openai_images,suno (vide = aucun)")
    sub.add_parser("git")
    sub.add_parser("doctor")
    a = ap.parse_args()
    {"check": act_check, "install": act_install, "configure": act_configure, "git": act_git, "doctor": act_doctor}[a.action](a)


if __name__ == "__main__":
    main()
