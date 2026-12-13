"""Contrôle des textes du jeu et de leurs traductions (gratuit, hors ligne).

  python tools/verifier_textes.py                              contrôle complet
  python tools/verifier_textes.py --valider en                 après avoir traduit : enregistre les traductions à jour
  python tools/verifier_textes.py --valider en --cles A,B      idem, et confirme A et B bien que leur traduction n'ait pas changé

Compare game/textes/source/*.csv aux fichiers de même nom dans game/textes/traductions/<langue>/.
Langues attendues : studio.config.json -> project.languages (la première est la langue principale). Voir tools/langues.py.

Erreurs :
- en-tête incorrect, clé en double, manquante ou en trop, texte vide, variables {x} ou balises [x] différentes ;
- traduction nouvelle ou périmée : le texte source a changé depuis (suivi dans docs/traduction/etat.json) ;
- texte écrit en dur dans une scène ou un script de game/ (sauf game/marketing/), ou clé inconnue ;
- dialogue (game/dialogues/*.json) illisible, avec une clé inconnue, ou contenant le texte lui-même au lieu de sa clé.
Alertes : traduction d'interface (interface.csv ou clé UI_…) plus longue de 30 % et d'au moins 5 caractères ; clés qui ne servent nulle part.

Texte à ne pas traduire (titre du jeu, texte de développement) : auto_translate_mode = 2 (Disabled) sur le nœud,
ou le commentaire « # non traduit » en fin de ligne dans un script.
Limite : les textes rangés dans des ressources .tres ou construits par le code ne sont pas tous détectés.
Fin : ligne "RESULT_JSON: {...}". Code de sortie 1 s'il y a des erreurs.
"""
import argparse, csv, hashlib, json, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common.studio import ROOT, StudioError, load_config, rel, result, run_main

GAME = ROOT / "game"
SOURCE = GAME / "textes" / "source"
TRADUCTIONS = GAME / "textes" / "traductions"
ETAT = ROOT / "docs" / "traduction" / "etat.json"
MARQUES = re.compile(r"\{[^{}]*\}|\[/?[a-z_]+[^\[\]]*\]")
MOT = re.compile(r"[^\W\d_]{2,}")
CHAINE = r'"((?:[^"\\]|\\.)*)"'
TEXTE_SCENE = re.compile(r"^((?:[\w/]*/)?(?:text|placeholder_text|tooltip_text|title|dialog_text|ok_button_text|cancel_button_text)) = "
                         + CHAINE, re.M | re.S)
TEXTE_CODE = re.compile(r"\b(?:text|placeholder_text|tooltip_text)\s*\+?=\s*" + CHAINE + r"|\bset_text\(\s*" + CHAINE)
CLE_CODE = re.compile(r"""\btr\(\s*&?["']([^"']*)["']""")


def lire(p: Path, langue: str, erreurs: list) -> dict:
    textes = {}
    with p.open(encoding="utf-8", newline="") as f:
        lignes = list(csv.reader(f))
    if not lignes or lignes[0] != ["keys", langue]:
        erreurs.append(f"{rel(p)} : la première ligne doit être « keys,{langue} » (UTF-8 sans BOM)")
        return textes
    for ligne in lignes[1:]:
        if not any(ligne):
            continue
        cle = ligne[0]
        if len(ligne) != 2:
            erreurs.append(f"{rel(p)} : {cle} a {len(ligne)} colonnes au lieu de 2 (guillemets oubliés ?)")
            continue
        if cle in textes:
            erreurs.append(f"{rel(p)} : clé en double {cle}")
        if not ligne[1].strip():
            erreurs.append(f"{rel(p)} : texte vide pour {cle}")
        textes[cle] = ligne[1]
    return textes


def empreinte(texte: str) -> str:
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:12]


def lire_etat() -> dict:
    """{langue: {clé: [empreinte du texte source, empreinte de la traduction]}}"""
    return json.loads(ETAT.read_text(encoding="utf-8")) if ETAT.exists() else {}


def textes_en_dur(cles: set, erreurs: list):
    def signaler(p, ligne, texte):
        erreurs.append(f"{rel(p)}:{ligne} : texte en dur ou clé inconnue « {texte[:60]} »")

    for p in sorted(GAME.rglob("*")):
        if p.suffix not in (".tscn", ".gd") or p.relative_to(GAME).parts[0] in (".godot", "addons", "tests", "marketing"):
            continue
        contenu = p.read_text(encoding="utf-8")
        if p.suffix == ".tscn":
            debut = 0
            for bloc in re.split(r"(?=^\[(?:node|sub_resource|resource|ext_resource|connection) )", contenu, flags=re.M):
                if not re.search(r"^auto_translate_mode = 2$", bloc, re.M):
                    for m in TEXTE_SCENE.finditer(bloc):
                        if MOT.search(m.group(2)) and m.group(2) not in cles:
                            signaler(p, contenu.count("\n", 0, debut + m.start()) + 1, m.group(2))
                debut += len(bloc)
            continue
        for n, ligne in enumerate(contenu.splitlines(), 1):
            if ligne.lstrip().startswith("#") or "# non traduit" in ligne:
                continue
            for m in TEXTE_CODE.finditer(ligne):
                texte = m.group(1) if m.group(1) is not None else m.group(2)
                if MOT.search(texte) and texte not in cles:
                    signaler(p, n, texte)
            for m in CLE_CODE.finditer(ligne):
                if m.group(1) not in cles:
                    signaler(p, n, m.group(1))


def dialogues(cles: set, erreurs: list):
    def parcourir(o, p):
        if isinstance(o, dict):
            if "cle" in o and o["cle"] not in cles:
                erreurs.append(f"{rel(p)} : clé {o['cle']} absente de game/textes/source/")
            if "cle" in o and "texte" in o:
                erreurs.append(f"{rel(p)} : {o['cle']} contient un « texte » : il va dans game/textes/source/, pas dans le JSON")
            for v in o.values():
                parcourir(v, p)
        elif isinstance(o, list):
            for v in o:
                parcourir(v, p)

    for p in sorted((GAME / "dialogues").rglob("*.json")):
        try:
            parcourir(json.loads(p.read_text(encoding="utf-8-sig")), p)
        except json.JSONDecodeError as e:
            erreurs.append(f"{rel(p)} : JSON illisible ({e})")


def inutilisees(cles: set) -> list:
    vus = set()
    for p in GAME.rglob("*"):
        if p.suffix in (".tscn", ".gd", ".tres", ".json") and ".godot" not in p.parts:
            vus |= set(re.findall(r"\w+", p.read_text(encoding="utf-8", errors="replace")))
    return sorted(cles - vus)


def controler(langues: list) -> dict:
    erreurs, alertes, vues = [], [], {}
    etat = lire_etat()
    a_traduire = {l: [] for l in langues[1:]}
    sources = {p.name: p for p in sorted(SOURCE.glob("*.csv"))}
    for nom, p in sources.items():
        src = lire(p, langues[0], erreurs)
        for cle in src:
            if cle in vues:
                erreurs.append(f"clé {cle} présente dans {vues[cle]} et {nom}")
            vues[cle] = nom
        for langue in langues[1:]:
            t = TRADUCTIONS / langue / nom
            if not t.exists():
                erreurs.append(f"{rel(t)} : fichier manquant")
                a_traduire[langue] += list(src)
                continue
            trad = lire(t, langue, erreurs)
            manquantes = [c for c in src if c not in trad]
            a_traduire[langue] += manquantes
            erreurs += [f"{rel(t)} : clé manquante {c}" for c in manquantes]
            erreurs += [f"{rel(t)} : clé en trop {c}" for c in trad if c not in src]
            for cle in [c for c in src if c in trad]:
                a, b = src[cle], trad[cle]
                if Counter(MARQUES.findall(a)) != Counter(MARQUES.findall(b)):
                    erreurs.append(f"{rel(t)} : variables ou balises différentes pour {cle}")
                if (nom == "interface.csv" or cle.startswith("UI_")) and len(b) > len(a) * 1.3 and len(b) - len(a) >= 5:
                    alertes.append(f"{rel(t)} : {cle} est long ({len(b)} caractères contre {len(a)})")
                connu = etat.get(langue, {}).get(cle)
                if connu != [empreinte(a), empreinte(b)]:
                    if connu and connu[0] != empreinte(a):
                        erreurs.append(f"{rel(t)} : {cle} à retraduire ou à confirmer, le texte source a changé")
                        a_traduire[langue].append(cle)
                    else:
                        erreurs.append(f"{rel(t)} : {cle} traduit mais pas encore validé (--valider {langue})")
    for langue in langues[1:]:
        for t in sorted((TRADUCTIONS / langue).glob("*.csv")):
            if t.name not in sources:
                erreurs.append(f"{rel(t)} : aucun fichier source du même nom")
    textes_en_dur(set(vues), erreurs)
    dialogues(set(vues), erreurs)
    seules = inutilisees(set(vues))
    if seules:
        alertes.append(f"{len(seules)} clé(s) ne servent nulle part : {', '.join(seules[:15])}{' …' if len(seules) > 15 else ''}")
    return {"erreurs": erreurs, "alertes": alertes, "a_traduire": a_traduire, "total": len(vues)}


def valider(langues: list, langue: str, confirmees: set) -> list:
    """Enregistre les traductions à jour. Refuse une traduction inchangée alors que sa source a changé, sauf si confirmée."""
    if langue not in langues[1:]:
        raise StudioError(f"{langue} n'est pas une langue de traduction (langues : {', '.join(langues)})")
    etat, refusees, nouveau = lire_etat(), [], {}
    ancien = etat.get(langue, {})
    for p in sorted(SOURCE.glob("*.csv")):
        t = TRADUCTIONS / langue / p.name
        if not t.exists():
            continue
        src, trad = lire(p, langues[0], []), lire(t, langue, [])
        for cle in [c for c in src if c in trad and trad[c].strip()]:
            paire = [empreinte(src[cle]), empreinte(trad[cle])]
            avant = ancien.get(cle)
            if avant and avant[0] != paire[0] and avant[1] == paire[1] and cle not in confirmees:
                refusees.append(cle)
                nouveau[cle] = avant
            else:
                nouveau[cle] = paire
    etat[langue] = nouveau
    ETAT.parent.mkdir(parents=True, exist_ok=True)
    ETAT.write_text(json.dumps(etat, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return refusees


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--valider", metavar="LANGUE")
    ap.add_argument("--cles", default="")
    a = ap.parse_args()
    langues = load_config().get("project", {}).get("languages") or ["fr"]
    if a.valider:
        for c in valider(langues, a.valider, {x.strip() for x in a.cles.split(",") if x.strip()}):
            print(f"NON VALIDÉ : {c} (la source a changé, pas la traduction : retraduis, ou confirme avec --cles {c})")

    r = controler(langues)
    for e in r["erreurs"]:
        print("ERREUR : " + e)
    for x in r["alertes"]:
        print("ALERTE : " + x)
    print(f"{r['total']} texte(s), langues : {', '.join(langues)}, {len(r['erreurs'])} erreur(s), {len(r['alertes'])} alerte(s)")
    result({"ok": not r["erreurs"], "texts": r["total"], "languages": langues, "to_translate": r["a_traduire"],
            "errors": r["erreurs"][:100], "warnings": r["alertes"][:100]})
    sys.exit(1 if r["erreurs"] else 0)


if __name__ == "__main__":
    run_main(main)
