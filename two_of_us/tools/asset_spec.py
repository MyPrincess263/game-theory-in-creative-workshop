"""Liste UNIQUE de tous les fichiers d'assets que le jeu sait utiliser (nom, taille a l'ecran, role)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from world import DECOR_RECT, ASSET_SIZE
from asset_loader import CHAR_FRAME

SCALE = 6          # les gabarits sont generes a 6x la taille logique (640x360 -> 3840x2160 pour le fond serait trop gros : voir BG)
EXPRS = ("neutral", "happy", "sad", "angry", "blush", "surprised")
SFX = ("blip", "tick", "pop", "good", "bad", "splash")
BG_SIZE = (1920, 1080)


def images():
    """[(chemin relatif a assets/images, (largeur_logique, hauteur_logique) ou None, taille conseillee (w,h), description)]"""
    L = []
    L.append(("apartment_bg.png", None, BG_SIZE, "FOND COMPLET de l'appartement (16:9), sans les meubles animes. Remplace tout le decor dessine par code."))
    for who in ("emma", "adam"):
        for e in EXPRS:
            L.append((f"portraits/{who}_{e}.png", (52, 52), (256, 256), f"Portrait {who}, expression {e} (carre, visage centre)."))
    L.append(("portraits/narrator.png", (52, 52), (256, 256), "Portrait du narrateur (carre)."))
    for who in ("emma", "adam"):
        fw, fh = CHAR_FRAME
        L.append((f"characters/{who}.png", None, (fw * 4 * 4, fh * 4 * 4), f"Feuille de sprites {who} : grille 4x4 (lignes: bas, gauche, droite, haut ; colonnes: immobile + 3 pas)."))
    wall = {"window": (80, 46), "bookshelf": (66, 52), "thermostat": (16, 24), "fridge": (38, 60), "sink": (92, 40), "stove": (42, 40),
            "calendar": (34, 40), "photo": (20, 26)}
    for k, sz in wall.items():
        L.append((f"furniture/{k}.png", sz, None, f"Meuble mural/cuisine fixe '{k}'."))
    dyn = [("tv", None, (30, 76)), ("table", None, (128, 50)), ("sideboard", None, (62, 34)), ("phone", None, (28, 26)),
           ("plant", "ok", (28, 40)), ("plant", "droopy", (28, 40)), ("plant", "mended", (28, 40)), ("plant", "broken", (40, 40)),
           ("boxes", "3", (66, 50)), ("boxes", "2", (66, 50)), ("boxes", "1", (66, 50)),
           ("couch", "pending", (92, 38)), ("couch", "window", (92, 38)), ("couch", "tv", (38, 92)), ("couch", "diagonal", (95, 88))]
    for k, st, sz in dyn:
        L.append((f"furniture/{k}_{st}.png" if st else f"furniture/{k}.png", sz, None, f"Meuble anime '{k}'" + (f", etat '{st}'." if st else ".")))
    for name, (x, y, w, h) in DECOR_RECT.items():
        L.append((f"decor/{name}.png", (w, h), None, f"Decor qui apparait pendant l'histoire : '{name}'."))
    return L


def audio():
    """Musiques + effets (les voix viennent de assets_checklist/voice_lines.csv)."""
    import sfx_catalogue
    L = [("music/theme", "Musique du jeu (boucle)."), ("music/menu", "Musique du menu titre (boucle).")]
    for name, group, dur, desc, where in sfx_catalogue.SFX:
        # les variantes (step_1, step_2...) sont comptees une par une
        L.append((f"sfx/{name}", f"{where} - {desc}"))
    return L
