"""Hook Claude Code -> tableau de bord.

Reçoit l'événement sur l'entrée standard (JSON) et met à jour logs/runtime/ :
  - status/<agent>.json    états des agents (directeur compris)
  - waiting.json           le directeur attend-il ton aval ? (alerte du tableau de bord)
  - events.jsonl           flux d'activité
  - sessions.json          transcripts à lire pour compter les tokens
  - agent_runs.jsonl       lancements de sous-agents (pour attribuer les tokens)
Au démarrage de session, lance le serveur du tableau de bord s'il ne tourne pas.

Ce script ne doit JAMAIS bloquer Claude Code : toute erreur est avalée, code de sortie 0.
"""
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

AGENT_TOOLS = ("Task", "Agent")


def load_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def dashboard_port() -> int:
    cfg = load_json(ROOT / "studio.config.json", {})
    return int(cfg.get("dashboard", {}).get("port", 8765))


def start_dashboard():
    port = dashboard_port()
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return  # déjà lancé
    except OSError:
        pass
    server = ROOT / "dashboard" / "server.py"
    kwargs = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(ROOT))
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED | NEW_GROUP | NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    exe = sys.executable
    if os.name == "nt" and exe.lower().endswith("python.exe"):
        w = Path(exe).with_name("pythonw.exe")
        if w.exists():
            exe = str(w)
    subprocess.Popen([exe, str(server)], **kwargs)


def set_waiting(runtime: Path, kind: str | None, message: str = ""):
    from common.studio import now_iso
    p = runtime / "waiting.json"
    if kind is None:
        if p.exists():
            p.unlink()
        return
    p.write_text(json.dumps({"kind": kind, "message": message, "since": now_iso()}, ensure_ascii=False), encoding="utf-8")


def main():
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    ev = json.loads(raw) if raw.strip() else {}
    from common.studio import RUNTIME, emit_event, now_iso, set_status, STATUS_DIR

    RUNTIME.mkdir(parents=True, exist_ok=True)
    name = ev.get("hook_event_name", "")
    tool = ev.get("tool_name", "")
    tin = ev.get("tool_input") or {}

    # Mémorise le transcript de la session (comptage des tokens)
    if ev.get("session_id") and ev.get("transcript_path"):
        sp = RUNTIME / "sessions.json"
        sessions = load_json(sp, {})
        if sessions.get(ev["session_id"]) != ev["transcript_path"]:
            sessions[ev["session_id"]] = ev["transcript_path"]
            sp.write_text(json.dumps(sessions, indent=1), encoding="utf-8")

    if name == "SessionStart":
        start_dashboard()
        set_waiting(RUNTIME, None)
        set_status("directeur", "en_cours", "Session ouverte")

    elif name == "UserPromptSubmit":
        set_waiting(RUNTIME, None)
        prompt = (ev.get("prompt") or "").strip().replace("\n", " ")
        set_status("directeur", "en_cours", "Nouvelle demande : " + prompt[:120])

    elif name == "Notification":
        msg = ev.get("message") or ""
        ntype = ev.get("notification_type") or ""
        low = msg.lower()
        if "permission" in low or ntype == "permission_prompt":
            kind = "aval"
        else:
            kind = "reponse"
        set_waiting(RUNTIME, kind, msg)
        set_status("directeur", "attente", ("Attend ton aval : " if kind == "aval" else "Attend ta réponse : ") + msg)

    elif name == "Stop":
        set_status("directeur", "attente", "A fini son tour : attend ta prochaine consigne")
        w = load_json(RUNTIME / "waiting.json", None)
        if not w or w.get("kind") != "aval":
            set_waiting(RUNTIME, "reponse", "Le directeur a terminé et attend ta prochaine consigne.")

    elif name == "PreToolUse" and tool in AGENT_TOOLS:
        agent = tin.get("subagent_type") or "general-purpose"
        desc = tin.get("description") or ""
        prompt = tin.get("prompt") or ""
        with (RUNTIME / "agent_runs.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": now_iso(), "agent": agent, "description": desc,
                                "prompt_head": prompt[:300], "session_id": ev.get("session_id")}, ensure_ascii=False) + "\n")
        set_status(agent, "en_cours", desc, task=_task_from_prompt(prompt))
        set_status("directeur", "en_cours", f"A lancé {agent} : {desc}")

    elif name == "PostToolUse":
        # Un outil a tourné : s'il y avait une demande d'autorisation, elle a été accordée.
        w = load_json(RUNTIME / "waiting.json", None)
        if w:
            set_waiting(RUNTIME, None)
            set_status("directeur", "en_cours", "Reprend le travail")
        if tool in AGENT_TOOLS:
            agent = tin.get("subagent_type") or "general-purpose"
            text = json.dumps(ev.get("tool_response"), ensure_ascii=False) if ev.get("tool_response") is not None else ""
            up = text.upper()
            if "STATUT : BLOQU" in up or "STATUT: BLOQU" in up:
                state, msg = "bloque", "Bloqué : voir son rapport"
            elif "STATUT : PARTIEL" in up or "STATUT: PARTIEL" in up:
                state, msg = "bloque", "Travail partiel : voir son rapport"
            else:
                state, msg = "termine", tin.get("description") or "Terminé"
            cur = load_json(STATUS_DIR / f"{agent}.json", {})
            if cur.get("state") != "bloque" or state == "bloque":
                set_status(agent, state, msg)
            emit_event("agent_fin", agent, f"{agent} a rendu son rapport ({state})")

    elif name == "SessionEnd":
        set_waiting(RUNTIME, None)
        set_status("directeur", "inactif", "Session fermée")


def _task_from_prompt(prompt: str) -> str:
    import re
    m = re.search(r"docs/taches/[\w\-./]+\.md", prompt or "")
    return m.group(0) if m else ""


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # ne jamais gêner Claude Code
        try:
            (ROOT / "logs" / "runtime").mkdir(parents=True, exist_ok=True)
            with (ROOT / "logs" / "runtime" / "hook_errors.log").open("a", encoding="utf-8") as f:
                f.write(f"{type(e).__name__}: {e}\n")
        except Exception:
            pass
    sys.exit(0)
