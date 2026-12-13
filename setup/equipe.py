"""Équipe du studio : active ou désactive des agents (Python standard).

  python setup/equipe.py list
  python setup/equipe.py set --active programmeur-gameplay,testeur-qa,designer-ui   (tous les autres sont désactivés)
  python setup/equipe.py enable --agents modeleur-3d
  python setup/equipe.py disable --agents modeleur-3d,compositeur

Un agent désactivé est rangé dans .claude/agents-inactifs/ : Claude Code ne le charge plus, et rien n'est perdu.
L'emplacement du fichier est la seule source de vérité.
Fin : ligne "RESULT_JSON: {...}". Code de sortie 1 en cas d'erreur (rien n'est alors déplacé).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTIFS = ROOT / ".claude" / "agents"
INACTIFS = ROOT / ".claude" / "agents-inactifs"
# Sans eux, le studio ne fonctionne pas : pas de code, et pas de commit sans passage QA.
OBLIGATOIRES = {"programmeur-gameplay", "testeur-qa"}

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def indispensables() -> set[str]:
    """Le traducteur l'est aussi dès que le jeu a plusieurs langues."""
    p = ROOT / "studio.config.json"
    langues = json.loads(p.read_text(encoding="utf-8-sig"))["project"].get("languages", []) if p.exists() else []
    return OBLIGATOIRES | ({"traducteur"} if len(langues) > 1 else set())


def noms(dossier: Path) -> set[str]:
    return {p.stem for p in dossier.glob("*.md")} if dossier.is_dir() else set()


def fail(msg: str):
    print(f"ERREUR : {msg}")
    print("RESULT_JSON: " + json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    sub.add_parser("set").add_argument("--active", required=True)
    for n in ("enable", "disable"):
        sub.add_parser(n).add_argument("--agents", required=True)
    a = ap.parse_args()

    actifs, inactifs = noms(ACTIFS), noms(INACTIFS)
    tous = actifs | inactifs
    voulus = set(actifs)
    if a.action != "list":
        demande = {x.strip() for x in (a.active if a.action == "set" else a.agents).split(",") if x.strip()}
        if demande - tous:
            fail(f"Agent(s) inconnu(s) : {', '.join(sorted(demande - tous))}. Connus : {', '.join(sorted(tous))}")
        voulus = {"set": demande, "enable": actifs | demande, "disable": actifs - demande}[a.action]
        requis = set() if a.action == "enable" else indispensables()
        if requis - voulus:
            fail(f"Agent(s) indispensable(s), impossible à désactiver : {', '.join(sorted(requis - voulus))}")
        if actifs & inactifs:
            fail(f"Agent(s) présent(s) dans les deux dossiers, à trier à la main : {', '.join(sorted(actifs & inactifs))}")

    actives, desactives = sorted(voulus - actifs), sorted(actifs - voulus)
    if desactives:
        INACTIFS.mkdir(parents=True, exist_ok=True)
    for n in desactives:
        (ACTIFS / f"{n}.md").rename(INACTIFS / f"{n}.md")
        # son ancien statut le ferait réapparaître sur le tableau de bord
        (ROOT / "logs" / "runtime" / "status" / f"{n}.json").unlink(missing_ok=True)
    for n in actives:
        (INACTIFS / f"{n}.md").rename(ACTIFS / f"{n}.md")

    print("Actifs     : " + ", ".join(sorted(voulus)))
    print("Désactivés : " + (", ".join(sorted(tous - voulus)) or "aucun"))
    if actives or desactives:
        print("Ouvre une nouvelle session Claude Code pour que la liste des agents soit à jour.")
    print("RESULT_JSON: " + json.dumps({"ok": True, "active": sorted(voulus), "inactive": sorted(tous - voulus),
                                        "changed": bool(actives or desactives)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
