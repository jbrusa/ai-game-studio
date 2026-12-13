"""Statut d'un agent pour le tableau de bord.

  python tools/status.py --agent sound-designer --state en_cours --msg "SFX de saut" --task docs/taches/xxx.md
  python tools/status.py --list
  python tools/status.py --reset            (remet tous les agents à « inactif »)

États : en_cours, attente, bloque, termine, inactif
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import STATES, STATUS_DIR, set_status, result, run_main


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent")
    ap.add_argument("--state", choices=STATES)
    ap.add_argument("--msg", default="")
    ap.add_argument("--task", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--reset", action="store_true")
    a = ap.parse_args()
    if a.list or a.reset:
        rows = []
        for p in sorted(STATUS_DIR.glob("*.json")) if STATUS_DIR.exists() else []:
            st = json.loads(p.read_text(encoding="utf-8"))
            if a.reset:
                st = set_status(st["agent"], "inactif", "")
            rows.append(st)
            print(f"{st['agent']:<22} {st['state']:<9} {st['updated']}  {st.get('message','')}")
        result({"ok": True, "statuses": rows})
        return
    if not (a.agent and a.state):
        ap.error("--agent et --state sont obligatoires (ou --list / --reset)")
    st = set_status(a.agent, a.state, a.msg, a.task)
    result({"ok": True, "status": st})


if __name__ == "__main__":
    run_main(main)
