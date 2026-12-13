"""Module commun à tous les outils du studio (Python standard uniquement).

- load_config() / get_key()   : configuration et clés API (.env), sans jamais afficher les clés
- http_json() / http_bytes()  : requêtes HTTP simples
- log_generation()            : journal des générations payantes -> logs/generations.jsonl
- set_status()                : statut des agents pour le tableau de bord -> logs/runtime/status/
- result()                    : ligne finale "RESULT_JSON: {...}" lue par les agents
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "logs"
RUNTIME = LOGS / "runtime"
STATUS_DIR = RUNTIME / "status"
GENERATIONS = LOGS / "generations.jsonl"
EVENTS = RUNTIME / "events.jsonl"

STATES = ("en_cours", "attente", "bloque", "termine", "inactif")

# Accents corrects dans la console Windows
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


class StudioError(Exception):
    pass


def now_iso() -> str:
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


# ---------------------------------------------------------------- configuration

def load_config() -> dict:
    for name in ("studio.config.json", "studio.config.example.json"):
        p = ROOT / name
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8-sig"))
    return {}


def _read_env() -> dict:
    env = {}
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def get_key(name: str, required: bool = True) -> str | None:
    """Clé API depuis l'environnement ou .env. Ne jamais l'afficher."""
    val = os.environ.get(name) or _read_env().get(name) or None
    if required and not val:
        raise StudioError(
            f"Clé {name} absente : l'utilisateur doit la renseigner dans le fichier .env (voir INSTALL.md, étape 5)."
        )
    return val


def tool_enabled(tool: str) -> bool:
    return bool(load_config().get("external_tools", {}).get(tool, False))


# ---------------------------------------------------------------- HTTP

def _request(method: str, url: str, headers: dict | None, body, timeout: int):
    data = None
    headers = dict(headers or {})
    if body is not None:
        if isinstance(body, (bytes, bytearray)):
            data = bytes(body)
        else:
            data = json.dumps(body).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")
    headers.setdefault("User-Agent", "game-studio-tools/1.0")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:1500]
        raise StudioError(f"HTTP {e.code} sur {method} {url} : {detail}") from None
    except urllib.error.URLError as e:
        raise StudioError(f"Réseau : impossible de joindre {url} ({e.reason})") from None


def http_json(method: str, url: str, headers: dict | None = None, body=None, timeout: int = 120) -> dict:
    _, _, raw = _request(method, url, headers, body, timeout)
    if not raw:
        return {}
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        raise StudioError(f"Réponse non JSON de {url} : {raw[:300]!r}") from None


def http_bytes(method: str, url: str, headers: dict | None = None, body=None, timeout: int = 300) -> tuple[bytes, dict]:
    _, hdrs, raw = _request(method, url, headers, body, timeout)
    return raw, hdrs


def download(url: str, dest: Path, timeout: int = 300) -> Path:
    raw, _ = http_bytes("GET", url, timeout=timeout)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    return dest


def poll(fn, interval: float = 5.0, timeout: float = 1200.0, on_tick=None):
    """Appelle fn() jusqu'à ce qu'elle renvoie autre chose que None."""
    start = time.time()
    while True:
        res = fn()
        if res is not None:
            return res
        if time.time() - start > timeout:
            raise StudioError(f"Délai dépassé ({int(timeout)} s)")
        if on_tick:
            on_tick(int(time.time() - start))
        time.sleep(interval)


# ---------------------------------------------------------------- fichiers

def out_path(path: str, force: bool = False) -> Path:
    """Chemin de sortie, relatif à la racine du studio. Refuse d'écraser un asset payé sans --force."""
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if p.exists() and not force:
        raise StudioError(f"{rel(p)} existe déjà. Choisissez un autre nom ou ajoutez --force pour l'écraser.")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def rel(p) -> str:
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


# ---------------------------------------------------------------- journal & statuts

def _append_jsonl(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def log_generation(tool: str, agent: str, kind: str, prompt: str, outputs: list, cost: dict | None = None,
                   meta: dict | None = None) -> dict:
    """Une ligne par génération externe. cost : ex. {"meshy_credits": 20} ou {"openai_usd_est": 0.04}."""
    entry = {
        "ts": now_iso(),
        "tool": tool,
        "agent": agent or "inconnu",
        "kind": kind,
        "prompt": prompt,
        "outputs": [rel(o) for o in outputs],
        "cost": cost or {},
        "meta": meta or {},
    }
    _append_jsonl(GENERATIONS, entry)
    emit_event("generation", agent or "inconnu", f"{tool}/{kind} → {', '.join(entry['outputs']) or '(aucun fichier)'}",
               {"cost": entry["cost"]})
    return entry


def emit_event(kind: str, agent: str, message: str, data: dict | None = None) -> None:
    try:
        _append_jsonl(EVENTS, {"ts": now_iso(), "kind": kind, "agent": agent, "message": message, "data": data or {}})
    except Exception:
        pass


def set_status(agent: str, state: str, msg: str = "", task: str = "") -> dict:
    if state not in STATES:
        raise StudioError(f"État inconnu : {state} (attendu : {', '.join(STATES)})")
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    p = STATUS_DIR / f"{agent}.json"
    prev = {}
    if p.exists():
        try:
            prev = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            prev = {}
    st = {
        "agent": agent,
        "state": state,
        "message": msg,
        "task": task or prev.get("task", ""),
        "updated": now_iso(),
        "since": prev.get("since") if prev.get("state") == state else now_iso(),
    }
    p.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
    emit_event("status", agent, f"{state} : {msg}", {"task": st["task"]})
    return st


def safe_status(agent: str | None, state: str, msg: str) -> None:
    """Statut 'best effort' depuis les outils (ne fait jamais échouer l'outil)."""
    if not agent:
        return
    try:
        set_status(agent, state, msg)
    except Exception:
        pass


def result(obj: dict) -> None:
    print("RESULT_JSON: " + json.dumps(obj, ensure_ascii=False))


def fail(msg: str, code: int = 1) -> None:
    print(f"ERREUR : {msg}", file=sys.stderr)
    result({"ok": False, "error": msg})
    sys.exit(code)


def run_main(main) -> None:
    """Exécute main() et transforme les StudioError en message clair + RESULT_JSON."""
    try:
        main()
    except StudioError as e:
        fail(str(e))
    except KeyboardInterrupt:
        fail("Interrompu", 130)
