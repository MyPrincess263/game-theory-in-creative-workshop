"""Prepare les personnages, portraits et l'UI de dialogue.
Usage (depuis le dossier two_of_us) :  python tools/import_characters_ui.py
Entrees (dossier assets_src/) : emma_sheet.png adam_sheet.png emma_portrait.png adam_portrait.png dialogue_box.png choice_window.png
Sorties : assets/images/characters/{emma,adam}.png (grille 4x4), portraits/{emma,adam}.png, ui/{panel,slot_sel,slot_unsel}.png"""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets_src")
OUT = os.path.join(ROOT, "assets", "images")
pygame.init(); pygame.display.set_mode((1, 1))
BG = np.array([35, 31, 28], dtype=float)      # fond sombre des captures
FW, FH = 44, 66                                # taille d'une frame (ratio 2:3)


def load(name):
    return pygame.image.load(os.path.join(SRC, name)).convert_alpha()


def remove_bg(surf):
    """Rend le fond sombre transparent (avec bords propres)."""
    a = pygame.surfarray.array3d(surf).astype(float)           # (w, h, 3)
    d = np.abs(a - BG).sum(axis=2)
    al = np.clip((d - 25) / 60, 0, 1)
    rgb = np.clip((a - BG * (1 - al)[..., None]) / np.maximum(al, 0.05)[..., None], 0, 255)
    out = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    pygame.surfarray.pixels3d(out)[:] = rgb.astype(np.uint8)
    al = np.where(al < 0.02, 0, al)
    pygame.surfarray.pixels_alpha(out)[:] = (al * 255).astype(np.uint8)
    return out


def save(path, surf):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    pygame.image.save(surf, p); print("ok", path)


# ---------- 1) feuilles de personnages : 6 colonnes x 4 lignes (bas, haut, droite, gauche) -> grille du jeu 4x4
SHEETS = {   # c0 = centre de la 1re colonne, pitch = ecart entre colonnes, rows = (y_debut, y_fin) de chaque ligne
    "emma": dict(c0=53, pitch=40.7, rows=[(10, 87), (87, 168), (168, 250), (250, 331)]),
    "adam": dict(c0=46, pitch=44.4, rows=[(10, 106), (106, 195), (195, 284), (284, 402)]),
}
ORDER = [0, 3, 2, 1]         # ordre du jeu : bas, gauche, droite, haut  -> lignes de la feuille d'origine
FRAMES = [0, 1, 2, 3]        # colonnes gardees : 0 = immobile, 1-2-3 = marche


def frame_from(sheet, c0, pitch, col, y0, y1):
    cx = c0 + col * pitch
    x0, x1 = int(cx - pitch / 2), int(cx + pitch / 2)
    cell = sheet.subsurface((max(0, x0), y0, min(sheet.get_width(), x1) - max(0, x0), y1 - y0)).copy()
    r = cell.get_bounding_rect()
    spr = cell.subsurface(r).copy()
    out = pygame.Surface((FW, FH), pygame.SRCALPHA)
    out.blit(spr, ((FW - r.w) // 2, FH - 2 - r.h))       # pieds en bas, centre
    return out


for who, cfg in SHEETS.items():
    sheet = remove_bg(load(f"{who}_sheet.png"))
    grid = pygame.Surface((FW * 4, FH * 4), pygame.SRCALPHA)
    for ri, src_row in enumerate(ORDER):
        y0, y1 = cfg["rows"][src_row]
        for ci, col in enumerate(FRAMES):
            grid.blit(frame_from(sheet, cfg["c0"], cfg["pitch"], col, y0, y1), (ci * FW, ri * FH))
    save(f"characters/{who}.png", grid)

# ---------- 2) portraits : fond bleu clair (comme le cadre de la boite) + carre
for who in ("emma", "adam"):
    p = remove_bg(load(f"{who}_portrait.png"))
    side = max(p.get_size())
    sq = pygame.Surface((side, side), pygame.SRCALPHA)
    sq.fill((198, 214, 238, 255))
    sq.blit(p, ((side - p.get_width()) // 2, side - p.get_height()))
    save(f"portraits/{who}.png", sq)

# ---------- 3) boite de dialogue : cadre parchemin propre (sans le faux portrait ni les faux traits) -> mini 9-slice 32x32
box = load("dialogue_box.png")                 # 256x64
b = 6
panel = pygame.Surface((32, 32), pygame.SRCALPHA)
panel.blit(box.subsurface((0, 0, b, b)), (0, 0))                       # coins
panel.blit(box.subsurface((250, 0, b, b)), (26, 0))
panel.blit(box.subsurface((0, 58, b, b)), (0, 26))
panel.blit(box.subsurface((250, 58, b, b)), (26, 26))
panel.blit(box.subsurface((100, 0, 20, b)), (6, 0))                    # bords
panel.blit(box.subsurface((100, 58, 20, b)), (6, 26))
panel.blit(box.subsurface((0, 20, b, 20)), (0, 6))
panel.blit(box.subsurface((250, 20, b, 20)), (26, 6))
panel.blit(box.subsurface((232, 20, 20, 20)), (6, 6))                  # centre (parchemin)
save("ui/panel.png", panel)

# ---------- 4) cases de choix : normale + selectionnee (sans la fleche rouge, le jeu la dessine)
win = load("choice_window.png")                # 132x72
sel = win.subsurface((10, 7, 112, 16)).copy()
pygame.draw.rect(sel, (255, 255, 255), (4, 5, 6, 6))                   # efface la fleche
save("ui/slot_sel.png", sel)
save("ui/slot_unsel.png", win.subsurface((10, 27, 112, 16)).copy())
print("Termine.")