"""Serveur local du tableau de bord du studio (Python standard, aucune dépendance).

  python dashboard/server.py              démarre sur http://localhost:8765 (lancé automatiquement par le hook SessionStart)
  python dashboard/server.py --summary    affiche un bilan texte (tokens, crédits) sans démarrer le serveur
  python dashboard/server.py --check      vérifie les sources de données et quitte

Sources lues (lecture seule) :
  logs/runtime/status/*.json     états des agents          (tools/status.py, hooks)
  logs/runtime/waiting.json      le directeur attend-il ton aval ?
  logs/runtime/events.jsonl      flux d'activité
  git log (toutes branches)      liste des commits
  logs/runtime/sessions.json     transcripts Claude Code -> tokens par agent
  logs/runtime/agent_runs.jsonl  lancements de sous-agents (attribution des tokens)
  logs/generations.jsonl         crédits des outils externes
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = Path(__file__).resolve().parent / "static"
RUNTIME = ROOT / "logs" / "runtime"
sys.path.insert(0, str(ROOT / "tools"))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def load_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def config() -> dict:
    return load_json(ROOT / "studio.config.json", None) or load_json(ROOT / "studio.config.example.json", {})


# Ordre d'affichage de l'équipe sur le tableau de bord (le directeur est toujours en premier).
# Un agent ajouté dans .claude/agents/ mais absent de cette liste s'affiche à la fin, par ordre alphabétique.
ORDRE_EQUIPE = [
    "scenariste", "concept-artist", "programmeur-gameplay", "modeleur-3d", "artiste-textures", "animateur-2d",
    "artiste-vfx", "designer-ui", "level-designer", "compositeur", "sound-designer",
    "ingenieur-outils", "chercheur-web", "traducteur", "testeur-qa", "marketing-social",
]


def agent_names() -> list[str]:
    presents = {p.stem for p in (ROOT / ".claude" / "agents").glob("*.md")}
    return ["directeur"] + [n for n in ORDRE_EQUIPE if n in presents] + sorted(presents - set(ORDRE_EQUIPE))


def tail_jsonl(p: Path, n: int) -> list[dict]:
    if not p.exists():
        return []
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    out = []
    for l in lines:
        try:
            out.append(json.loads(l))
        except Exception:
            pass
    return out


# ------------------------------------------------------------------ tokens

class TokenCounter:
    """Lit les transcripts Claude Code (JSONL) de façon incrémentale et compte les tokens par agent."""

    def __init__(self):
        self.files: dict[str, dict] = {}  # chemin -> {offset, agent, seen_ids}
        self.totals: dict[str, dict] = {}
        self.lock = threading.Lock()

    @staticmethod
    def _empty():
        return {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "messages": 0}

    def _add(self, agent: str, usage: dict):
        t = self.totals.setdefault(agent, self._empty())
        t["input"] += int(usage.get("input_tokens") or 0)
        t["output"] += int(usage.get("output_tokens") or 0)
        t["cache_read"] += int(usage.get("cache_read_input_tokens") or 0)
        t["cache_write"] += int(usage.get("cache_creation_input_tokens") or 0)
        t["messages"] += 1

    def _runs(self) -> list[dict]:
        return tail_jsonl(RUNTIME / "agent_runs.jsonl", 2000)

    def _identify(self, path: Path, first_lines: list[dict]) -> str:
        """Retrouve le type d'agent d'un transcript de sous-agent grâce au début du prompt."""
        prompt = ""
        for d in first_lines:
            if d.get("type") == "user":
                c = (d.get("message") or {}).get("content")
                if isinstance(c, str):
                    prompt = c
                elif isinstance(c, list):
                    prompt = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                if prompt:
                    break
        head = prompt.strip()[:120]
        if head:
            for r in reversed(self._runs()):
                ph = (r.get("prompt_head") or "").strip()
                if ph and (ph[:120] == head or head.startswith(ph[:80]) or ph.startswith(head[:80])):
                    return r.get("agent") or "sous-agent"
        for d in first_lines:
            for k in ("subagent_type", "agentType", "agent_type"):
                if d.get(k):
                    return d[k]
        return "sous-agent"

    def _scan(self, path: Path, default_agent: str):
        key = str(path)
        st = self.files.get(key)
        try:
            size = path.stat().st_size
        except OSError:
            return
        if st is None:
            st = {"offset": 0, "agent": default_agent, "seen": set(), "identified": default_agent != "?"}
            self.files[key] = st
        if size <= st["offset"]:
            return
        with path.open("rb") as f:
            f.seek(st["offset"])
            chunk = f.read()
        last_nl = chunk.rfind(b"\n")
        if last_nl < 0:
            return
        st["offset"] += last_nl + 1
        rows = []
        for line in chunk[: last_nl + 1].splitlines():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
        if not st["identified"]:
            st["agent"] = self._identify(path, rows[:10])
            st["identified"] = True
        for d in rows:
            msg = d.get("message") or {}
            usage = msg.get("usage")
            if d.get("type") != "assistant" or not usage:
                continue
            mid = msg.get("id") or d.get("uuid")
            if mid in st["seen"]:
                continue
            st["seen"].add(mid)
            agent = st["agent"]
            if d.get("isSidechain") and agent == "directeur":
                agent = "sous-agent"
            self._add(agent, usage)

    def refresh(self) -> dict:
        with self.lock:
            sessions = load_json(RUNTIME / "sessions.json", {})
            for tp in sessions.values():
                p = Path(tp)
                if p.exists():
                    self._scan(p, "directeur")
                sub = p.with_suffix("") / "subagents"
                if sub.is_dir():
                    for sp in sorted(sub.glob("*.jsonl")):
                        self._scan(sp, "?")
            return json.loads(json.dumps(self.totals))


TOKENS = TokenCounter()


# ------------------------------------------------------------------ crédits

def credits_summary() -> dict:
    per_tool: dict[str, dict] = {}
    entries = tail_jsonl(ROOT / "logs" / "generations.jsonl", 100000)
    for e in entries:
        t = per_tool.setdefault(e.get("tool", "?"), {"generations": 0, "cost": {}, "last": None})
        t["generations"] += 1
        t["last"] = e.get("ts")
        for k, v in (e.get("cost") or {}).items():
            if isinstance(v, (int, float)) and not k.endswith(("_after", "_remaining")):
                t["cost"][k] = round(t["cost"].get(k, 0) + v, 4)
    recent = [{"ts": e.get("ts"), "tool": e.get("tool"), "agent": e.get("agent"), "kind": e.get("kind"),
               "outputs": e.get("outputs"), "cost": e.get("cost"), "prompt": (e.get("prompt") or "")[:140]}
              for e in entries[-25:]][::-1]
    return {"per_tool": per_tool, "recent": recent, "total_generations": len(entries)}


class Balances:
    """Soldes réels (appels gratuits), mis en cache 10 minutes."""

    def __init__(self):
        self.data = {}
        self.ts = 0.0
        self.lock = threading.Lock()

    def get(self, force=False) -> dict:
        with self.lock:
            if not force and time.time() - self.ts < 600:
                return self.data
            tools = config().get("external_tools", {})
            out = {}
            cmds = {"meshy": ["tools/meshy.py", "balance"], "elevenlabs": ["tools/elevenlabs.py", "balance"]}
            for name, cmd in cmds.items():
                if not tools.get(name):
                    continue
                try:
                    r = subprocess.run([sys.executable, *cmd], cwd=str(ROOT), capture_output=True, text=True,
                                       encoding="utf-8", timeout=30)
                    line = [l for l in r.stdout.splitlines() if l.startswith("RESULT_JSON:")]
                    out[name] = json.loads(line[-1][12:]) if line else {"ok": False, "error": r.stderr[-300:]}
                except Exception as e:
                    out[name] = {"ok": False, "error": str(e)}
            if tools.get("openai_images"):
                out["openai_images"] = {"ok": True, "note": "Solde non disponible par API standard : coûts estimés à partir des tokens."}
            if tools.get("suno"):
                out["suno"] = {"ok": True, "note": "À compléter avec tools/suno.py balance (INSTALL étape 7)."}
            self.data, self.ts = {"fetched": time.strftime("%H:%M:%S"), "tools": out}, time.time()
            return self.data


BALANCES = Balances()


# ------------------------------------------------------------------ commits Git

class Commits:
    """Liste des commits du dépôt (toutes branches), relue au plus toutes les 5 secondes."""
    MAX = 200

    def __init__(self):
        self.cache = {"repo": False, "branch": "", "total": 0, "list": []}
        self.at = 0.0
        self.lock = threading.Lock()

    @staticmethod
    def _git(*args) -> str | None:
        try:
            r = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=10,
                               creationflags=0x08000000 if sys.platform == "win32" else 0)  # pas de fenêtre console
            return r.stdout if r.returncode == 0 else None
        except Exception:
            return None

    @staticmethod
    def _branche(ref: str) -> str:
        for pre in ("refs/heads/", "refs/remotes/", "refs/tags/"):
            if ref.startswith(pre):
                return ref[len(pre):]
        return ref

    def get(self) -> dict:
        with self.lock:
            if time.time() - self.at < 5:
                return self.cache
            self.at = time.time()
            if self._git("rev-parse", "--is-inside-work-tree") is None:
                self.cache = {"repo": False, "branch": "", "total": 0, "list": []}
                return self.cache
            branch = (self._git("branch", "--show-current") or "").strip()
            total = (self._git("rev-list", "--all", "--count") or "0").strip()
            log = self._git("log", "--all", "--source", f"-n{self.MAX}", "--date-order",
                            "--format=%h%x1f%cI%x1f%S%x1f%an%x1f%s") or ""
            items = []
            for line in log.splitlines():
                parts = line.split("")
                if len(parts) == 5:
                    h, ts, ref, auteur, msg = parts
                    items.append({"hash": h, "ts": ts, "branch": self._branche(ref), "author": auteur, "message": msg})
            self.cache = {"repo": True, "branch": branch, "total": int(total) if total.isdigit() else len(items),
                          "list": items}
            return self.cache


COMMITS = Commits()


# ------------------------------------------------------------------ état global

def state() -> dict:
    statuses = {}
    sd = RUNTIME / "status"
    if sd.exists():
        for p in sd.glob("*.json"):
            d = load_json(p, None)
            if d:
                statuses[d.get("agent", p.stem)] = d
    tokens = TOKENS.refresh()
    agents = []
    for name in agent_names() + sorted(set(statuses) - set(agent_names())):
        st = statuses.get(name, {"agent": name, "state": "inactif", "message": "", "task": "", "updated": None})
        st = dict(st)
        st["tokens"] = tokens.get(name, TokenCounter._empty())
        agents.append(st)
    for extra in sorted(set(tokens) - {a["agent"] for a in agents}):
        agents.append({"agent": extra, "state": "inactif", "message": "", "task": "", "updated": None, "tokens": tokens[extra]})
    tot = TokenCounter._empty()
    for t in tokens.values():
        for k in tot:
            tot[k] += t[k]
    cfg = config()
    return {
        "project": cfg.get("project", {}),
        "git": cfg.get("git", {}),
        "waiting": load_json(RUNTIME / "waiting.json", None),
        "agents": agents,
        "tokens_total": tot,
        "credits": credits_summary(),
        "events": tail_jsonl(RUNTIME / "events.jsonl", 60)[::-1],
        "commits": COMMITS.get(),
        "now": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }


# ------------------------------------------------------------------ HTTP

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj):
        self._send(200, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        try:
            if path == "/api/state":
                return self._json(state())
            if path == "/api/balances":
                return self._json(BALANCES.get(force="refresh=1" in self.path))
            if path == "/api/ping":
                return self._json({"ok": True, "app": "studio-dashboard"})
            name = "index.html" if path in ("/", "") else path.lstrip("/")
            f = (STATIC / name).resolve()
            if STATIC.resolve() not in f.parents or not f.is_file():
                return self._send(404, b"introuvable", "text/plain")
            ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                     ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
                     ".jpg": "image/jpeg", ".webp": "image/webp"}.get(f.suffix.lower(), "application/octet-stream")
            return self._send(200, f.read_bytes(), ctype)
        except Exception as e:
            return self._send(500, f"erreur : {e}".encode("utf-8"), "text/plain; charset=utf-8")


def print_summary():
    s = state()
    p = s["project"]
    print(f"Projet : {p.get('name')}  ({p.get('dimension')})")
    print("\nTokens par agent (entrée / sortie / cache lu / cache écrit) :")
    for a in s["agents"]:
        t = a["tokens"]
        if t["messages"]:
            print(f"  {a['agent']:<22} {t['input']:>9} / {t['output']:>8} / {t['cache_read']:>10} / {t['cache_write']:>9}")
    t = s["tokens_total"]
    print(f"  {'TOTAL':<22} {t['input']:>9} / {t['output']:>8} / {t['cache_read']:>10} / {t['cache_write']:>9}")
    print("\nCrédits des outils externes :")
    pt = s["credits"]["per_tool"]
    if not pt:
        print("  (aucune génération pour l'instant)")
    for tool, d in pt.items():
        print(f"  {tool:<14} {d['generations']:>4} génération(s)  {d['cost']}")
    w = s["waiting"]
    if w:
        print(f"\nLe directeur attend : {w.get('message')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.summary:
        print_summary()
        return
    if a.check:
        s = state()
        print(f"Agents connus : {len(s['agents'])} | générations journalisées : {s['credits']['total_generations']} | "
              f"événements : {len(s['events'])} | commits : {s['commits']['total']} | fichiers statiques : {'OK' if (STATIC / 'index.html').exists() else 'MANQUANTS'}")
        print("RESULT_JSON: " + json.dumps({"ok": (STATIC / "index.html").exists()}))
        return
    port = a.port or int(config().get("dashboard", {}).get("port", 8765))
    RUNTIME.mkdir(parents=True, exist_ok=True)
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        print(f"Le port {port} est déjà utilisé : le tableau de bord tourne sans doute déjà sur http://localhost:{port}")
        return
    print(f"Tableau de bord : http://localhost:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
