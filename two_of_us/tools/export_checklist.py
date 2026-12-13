"""Liste TOUTES les repliques du jeu a doubler, avec le nom de fichier exact attendu.

    python tools/export_checklist.py [nb_parties]      (defaut 400, ~1 min)

Deux sources, fusionnees :
  1. DYNAMIQUE : un robot joue nb_parties week-ends complets avec des choix aleatoires et note chaque replique affichee
     (c'est la seule facon d'obtenir les repliques a variables : temperature, vote des courses, tours de jeu...).
  2. STATIQUE : le code de scenarios/*.py est lu tel quel, ce qui rattrape les repliques de branches rares que le robot n'a pas croisees.
Sorties (dossier assets_checklist/) :
  voice_lines.csv                 tout, une ligne par fichier a creer
  VOICE_SCRIPT_adam.txt / _emma.txt / _narrator.txt    scripts a lire/coller dans ton generateur de voix, ranges par scene
Les lignes de type 'prompt' sont les textes de choix du narrateur ("What do you do?") : optionnelles."""
import os, sys, csv, ast, re
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
import tempfile
import save
save.PATH = type(save.PATH)(tempfile.mkdtemp()) / "t.json"      # ne touche JAMAIS a ta sauvegarde
import ui

SCENES = {   # fichier -> (ordre, libelle lisible)
    "intro": (0, "Friday - Arrival"), "thermostat": (1, "Friday - The thermostat"), "couch": (2, "Friday - The couch"),
    "movie": (3, "Friday - Movie night"), "remote": (4, "Friday - The remote"), "talk": (5, "Conversations with Adam (any day)"),
    "objects": (6, "Exploring objects (any day)"), "flavor": (7, "Object comments (any day)"), "events": (8, "Night events and day changes"),
    "dishes": (9, "Saturday - The dishes"), "grocery": (10, "Saturday - The groceries"), "surprise": (11, "Sunday - The surprise"),
    "finale": (12, "Sunday - The finale"), "other": (13, "Other"),
}
SPEAKERS = ("adam", "emma", "narrator")


def scene_of(app):
    """Fichier du scenario qui a produit la replique : on descend la chaine de 'yield from' jusqu'au generateur le plus profond."""
    try:
        g = app.gen
        while getattr(g, "gi_yieldfrom", None) is not None and hasattr(g.gi_yieldfrom, "gi_code"):
            g = g.gi_yieldfrom
        return os.path.splitext(os.path.basename(g.gi_code.co_filename))[0]
    except Exception:
        return "other"


def dynamic_lines(n):
    from scenes import apartment
    import playthrough
    ui.LINE_LOG = []
    cur = {"app": None}
    orig_adv, orig_say = apartment.ApartmentScene._advance, ui.DialogueBox.say

    def adv(self, value):
        cur["app"] = self
        return orig_adv(self, value)

    def say(self, *a, **k):
        before = len(ui.LINE_LOG)
        orig_say(self, *a, **k)
        if len(ui.LINE_LOG) > before and cur["app"] is not None:
            ui.LINE_LOG[-1] = ui.LINE_LOG[-1] + (scene_of(cur["app"]),)
    apartment.ApartmentScene._advance, ui.DialogueBox.say = adv, say
    for s in range(n):
        playthrough.play(1000 + s, explore=(s % 4 != 0))
    apartment.ApartmentScene._advance, ui.DialogueBox.say = orig_adv, orig_say
    return ui.LINE_LOG


def _strings(node):
    """Toutes les chaines litterales d'une expression (listes, if/else, indices...). Les f-strings sont ignorees : leurs morceaux
    ne sont pas des repliques, les vraies versions (avec les valeurs) viennent du robot de test."""
    out = []

    def walk(n):
        if isinstance(n, ast.JoinedStr):
            return
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.append(n.value)
        for c in ast.iter_child_nodes(n):
            walk(c)
    walk(node)
    return out


def static_lines():
    """[(speaker, text, expr, kind, scene)] lu directement dans scenarios/*.py"""
    found = []
    d = os.path.join(ROOT, "scenarios")
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".py") or fn in ("commands.py", "dsl.py", "__init__.py"):
            continue
        scene = fn[:-3]
        tree = ast.parse(open(os.path.join(d, fn), encoding="utf-8").read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                name, args = n.func.id, n.args
                if name in ("A", "E", "N") and args:
                    sp = {"A": "adam", "E": "emma", "N": "narrator"}[name]
                    for t in _strings(args[0]):
                        found.append((sp, t, "neutral", "say", scene))
                elif name == "Say" and len(args) >= 2 and isinstance(args[0], ast.Constant):
                    for t in _strings(args[1]):
                        found.append((args[0].value, t, "neutral", "say", scene))
                elif name == "Choose":
                    sp = "narrator"
                    for kw in n.keywords:
                        if kw.arg == "speaker" and isinstance(kw.value, ast.Constant):
                            sp = kw.value.value
                    if len(args) >= 2 and isinstance(args[1], ast.Constant) and isinstance(args[1].value, str):
                        found.append((sp, args[1].value, "neutral", "prompt", scene))
            # tuples ("emma", "texte", "expr") comme dans flavor.py
            if isinstance(n, ast.Tuple) and len(n.elts) == 3 and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts):
                a, b, _c = (e.value for e in n.elts)
                if a in SPEAKERS:
                    found.append((a, b, "neutral", "say", scene))
    # blagues de talk.py : tuples de 3 chaines dits Adam / Emma / Adam
    tree = ast.parse(open(os.path.join(d, "talk.py"), encoding="utf-8").read())
    for n in ast.walk(tree):
        if isinstance(n, ast.Tuple) and len(n.elts) == 3 and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts):
            for sp, e in zip(("adam", "emma", "adam"), n.elts):
                found.append((sp, e.value, "neutral", "say", "talk"))
    # indices et souvenirs lus par Emma (surprise.py CLUE_LINES, finale.py clue_lines / items)
    for fn, spk in (("surprise.py", "emma"), ("finale.py", "emma")):
        tree = ast.parse(open(os.path.join(d, fn), encoding="utf-8").read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Dict) and fn == "surprise.py":
                for v in n.values:
                    if isinstance(v, ast.Constant) and isinstance(v.value, str) and len(v.value) > 12:
                        found.append((spk, v.value, "neutral", "say", fn[:-3]))
    return found


def main():
    from ui import auto_voice_key
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    dyn = dynamic_lines(n)
    rows, seen = [], {}
    for item in dyn:
        speaker, text, key, expr, kind = item[:5]
        scene = item[5] if len(item) > 5 else "other"
        if key in seen:
            continue
        seen[key] = len(rows)
        rows.append({"speaker": speaker, "kind": kind, "scene": scene, "expr": expr, "text": text, "key": key, "source": "game"})
    extra = 0
    for speaker, text, expr, kind, scene in static_lines():
        if speaker not in SPEAKERS or not any(c.isalpha() for c in text):
            continue
        key = auto_voice_key(speaker, text)
        if key in seen:
            continue
        seen[key] = len(rows)
        extra += 1
        rows.append({"speaker": speaker, "kind": kind, "scene": scene, "expr": expr, "text": text, "key": key, "source": "code"})
    # tri : ordre de l'histoire, puis ordre de rencontre
    rows = [r for _, r in sorted(enumerate(rows), key=lambda t: (SCENES.get(t[1]["scene"], SCENES["other"])[0], t[0]))]
    counters = {s: 0 for s in SPEAKERS}
    for r in rows:
        counters[r["speaker"]] += 1
        r["id"] = f"{r['speaker']}_{counters[r['speaker']]:03d}"
        r["save_as"] = f"assets/audio/{r['key']}.mp3"
    out_dir = os.path.join(ROOT, "assets_checklist")
    os.makedirs(out_dir, exist_ok=True)
    cols = ["id", "speaker", "kind", "scene", "expr", "text", "key", "save_as", "source"]
    with open(os.path.join(out_dir, "voice_lines.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    EXPR = {"neutral": "", "happy": "happy, smiling", "sad": "sad / deflated", "angry": "angry / indignant", "blush": "shy, flustered, warm",
            "surprised": "surprised, startled"}
    for sp in SPEAKERS:
        mine = [r for r in rows if r["speaker"] == sp]
        with open(os.path.join(out_dir, f"VOICE_SCRIPT_{sp}.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"VOICE SCRIPT - {sp.upper()} - {len(mine)} lines\n")
            fh.write("Generate each line, save it as the file shown on the right. Same order as the story.\n")
            fh.write("[opt] = narrator choice prompt, optional (the game stays silent if the file is missing).\n")
            last = None
            for r in mine:
                if r["scene"] != last:
                    last = r["scene"]
                    fh.write(f"\n===== {SCENES.get(last, SCENES['other'])[1]} =====\n")
                tag = " [opt]" if r["kind"] == "prompt" else ""
                mood = f"  ({EXPR[r['expr']]})" if EXPR.get(r["expr"]) else ""
                fh.write(f"\n{r['id']}{tag}{mood}\n{r['text']}\n  -> {r['save_as']}\n")
    per = {s: sum(1 for r in rows if r["speaker"] == s) for s in SPEAKERS}
    print(f"{len(rows)} voice lines ({n} games + code scan: {extra} added from code) -> assets_checklist/  {per}")


if __name__ == "__main__":
    main()
