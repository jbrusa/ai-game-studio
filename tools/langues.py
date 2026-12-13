"""Langues du jeu : les voir, en ajouter, en retirer, changer la langue principale (gratuit, hors ligne).

  python tools/langues.py list
  python tools/langues.py ajouter --langue es
  python tools/langues.py retirer --langue es        (les fichiers traduits sont conservés)
  python tools/langues.py principale --langue en     (échange les textes source et les traductions)
  python tools/langues.py sync                       (déclare les traductions dans game/project.godot)

La liste est dans studio.config.json -> project.languages ; la PREMIÈRE est la langue principale de développement.
« sync » ne déclare que les fichiers .translation déjà créés par l'import de Godot :
après un nouveau CSV, lance d'abord python tools/godot/check_project.py, puis sync. Ferme l'éditeur Godot avant.
Fin : ligne "RESULT_JSON: {...}".
"""
import argparse, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import ROOT, StudioError, load_config, result, run_main
import verifier_textes as vt

CONFIG = ROOT / "studio.config.json"
PROJET = ROOT / "game" / "project.godot"
CODE = re.compile(r"[a-z]{2,3}(_[A-Z][a-z]{3})?(_[A-Z]{2})?")


def enregistrer(langues: list):
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    cfg["project"]["languages"] = langues
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sync(langues: list) -> list:
    """Écrit la section [internationalization] de project.godot. Renvoie les CSV pas encore importés par Godot."""
    chemins, absents = [], []
    for i, langue in enumerate(langues):
        for nom in sorted(p.name for p in vt.SOURCE.glob("*.csv")):
            csv_ = vt.SOURCE / nom if i == 0 else vt.TRADUCTIONS / langue / nom
            if not csv_.exists():
                continue
            t = csv_.with_name(f"{csv_.stem}.{langue}.translation")
            if t.exists():
                chemins.append("res://" + t.relative_to(ROOT / "game").as_posix())
            else:
                absents.append(csv_.relative_to(ROOT).as_posix())
    txt = PROJET.read_text(encoding="utf-8")
    m = re.search(r"^\[internationalization\]\n(.*?)(?=^\[|\Z)", txt, re.M | re.S)
    autres = [l for l in (m.group(1) if m else "").splitlines()
              if l.strip() and not l.startswith(("locale/translations=", "locale/fallback="))]
    lignes = ["locale/translations=PackedStringArray(" + ", ".join(f'"{c}"' for c in chemins) + ")",
              f'locale/fallback="{langues[0]}"', *autres]
    section = "[internationalization]\n\n" + "\n".join(lignes) + "\n"
    if m:
        txt = txt[:m.start()] + section + ("\n" if m.end() < len(txt) else "") + txt[m.end():]
    else:
        txt = txt.rstrip("\n") + "\n\n" + section
    PROJET.write_text(txt, encoding="utf-8", newline="\n")
    return absents


def changer_principale(langues: list, nouvelle: str) -> list:
    ancienne = langues[0]
    sources = sorted(vt.SOURCE.glob("*.csv"))
    if sources:
        if nouvelle not in langues:
            raise StudioError(f"Des textes existent déjà : ajoute d'abord {nouvelle}, fais-la traduire, puis recommence.")
        erreurs = vt.controler(langues)["erreurs"]
        if erreurs:
            raise StudioError(f"{len(erreurs)} erreur(s) dans les textes : lance python tools/verifier_textes.py et corrige avant.")
        (vt.TRADUCTIONS / ancienne).mkdir(parents=True, exist_ok=True)
        for s in sources:
            t = vt.TRADUCTIONS / nouvelle / s.name
            for p, code in ((s, ancienne), (t, nouvelle)):  # fichiers générés par Godot, recréés à l'import
                p.with_name(p.name + ".import").unlink(missing_ok=True)
                p.with_name(f"{p.stem}.{code}.translation").unlink(missing_ok=True)
            s.replace(vt.TRADUCTIONS / ancienne / s.name)
            t.replace(s)
    langues = [nouvelle] + [l for l in langues if l != nouvelle]
    if sources:
        vt.ETAT.unlink(missing_ok=True)
        for l in langues[1:]:
            vt.valider(langues, l, set())
    return langues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    for n in ("list", "sync"):
        sub.add_parser(n)
    for n in ("ajouter", "retirer", "principale"):
        sub.add_parser(n).add_argument("--langue", required=True, help="code Godot : fr, en, pt_BR, zh_CN…")
    a = ap.parse_args()

    langues = load_config().get("project", {}).get("languages") or ["fr"]
    absents = []
    if a.action != "list":
        if not CONFIG.exists():
            raise StudioError("studio.config.json absent : les langues se règlent dans un jeu installé (INSTALL.md), pas dans le template.")
        if a.action != "sync":
            if not CODE.fullmatch(a.langue):
                raise StudioError(f"Code de langue invalide : {a.langue} (exemples : fr, en, pt_BR, zh_CN)")
            if a.action == "ajouter":
                langues = langues + [a.langue] if a.langue not in langues else langues
            elif a.action == "retirer":
                if a.langue == langues[0]:
                    raise StudioError("C'est la langue principale : choisis-en d'abord une autre avec « principale ».")
                if a.langue not in langues:
                    raise StudioError(f"{a.langue} n'est pas dans la liste : {', '.join(langues)}")
                langues = [l for l in langues if l != a.langue]
            elif a.langue != langues[0]:
                langues = changer_principale(langues, a.langue)
            enregistrer(langues)
        absents = sync(langues)

    print(f"Langue principale : {langues[0]}\nTraductions       : {', '.join(langues[1:]) or 'aucune'}")
    if absents:
        print("À importer dans Godot (check_project.py), puis relancer sync : " + ", ".join(absents))
    if len(langues) > 1 and not (ROOT / ".claude" / "agents" / "traducteur.md").exists():
        print("Le traducteur est désactivé : python setup/equipe.py enable --agents traducteur")
    result({"ok": True, "languages": langues, "to_import": absents})


if __name__ == "__main__":
    run_main(main)
