"""Cree assets_templates/ : un gabarit PNG etiquete pour CHAQUE image possible (bonne taille/ratio), + layout_guide.png.
Dessine par-dessus, puis copie le fichier dans assets/images/ (meme chemin)."""
import os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame
from pathlib import Path
import asset_spec as S
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets_templates"
pygame.init(); pygame.display.set_mode((10, 10))
font = lambda n: pygame.font.Font(None, n)


def label(surf, text, y, size, col=(40, 30, 40)):
    img = font(size).render(text, True, col)
    surf.blit(img, img.get_rect(center=(surf.get_width() // 2, y)))


made = 0
for rel, logical, rec, desc in S.images():
    if rel == "apartment_bg.png":
        continue
    if rec is None:
        rec = (logical[0] * S.SCALE, logical[1] * S.SCALE)
    w, h = rec
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if rel.startswith("characters/"):
        fw, fh = w // 4, h // 4
        for r, d in enumerate(("down", "left", "right", "up")):
            for c in range(4):
                rr = pygame.Rect(c * fw + 4, r * fh + 4, fw - 8, fh - 8)
                pygame.draw.rect(s, (255, 214, 190, 150), rr, border_radius=10)
                pygame.draw.rect(s, (90, 60, 60), rr, 3, border_radius=10)
                pygame.draw.line(s, (200, 40, 40), (rr.centerx - 20, rr.bottom - 8), (rr.centerx + 20, rr.bottom - 8), 4)  # pieds
                label(s, f"{d} {'idle' if c == 0 else 'walk' + str(c)}", rr.y + 24, max(18, fw // 6))
    else:
        pygame.draw.rect(s, (255, 230, 150, 150), s.get_rect(), border_radius=12)
        pygame.draw.rect(s, (90, 60, 60), s.get_rect(), 4, border_radius=12)
        name = Path(rel).stem
        label(s, name, h // 2 - 10, max(18, min(w // 8, h // 4)))
        label(s, f"{w}x{h}", h // 2 + max(14, h // 8), max(16, h // 10))
    p = OUT / "images" / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(s, str(p)); made += 1

# fond : le decor actuel (dessine par code), vide de meubles animes, avec cadres numerotes
from state import GameState
from world import World, DECOR_RECT
w = World(GameState())
bg = pygame.transform.smoothscale(w.bg, S.BG_SIZE)
(OUT / "images").mkdir(parents=True, exist_ok=True)
pygame.image.save(bg, str(OUT / "images" / "apartment_bg_EXAMPLE_current_art.png"))
k = S.BG_SIZE[0] / 640
g = bg.copy()
for f in w.furn:
    r = pygame.Rect(f.rect.x * k, f.rect.y * k, f.rect.w * k, f.rect.h * k)
    col = (255, 60, 60) if f.dynamic else (40, 120, 255)
    pygame.draw.rect(g, col, r, 3)
    t = font(28).render(f"{f.id}{' (anime: PAS dans le fond)' if f.dynamic else ''}", True, col)
    g.blit(t, (r.x, max(0, r.y - 22)))
for name, (x, y, ww, hh) in DECOR_RECT.items():
    r = pygame.Rect(x * k, y * k, ww * k, hh * k)
    pygame.draw.rect(g, (40, 170, 70), r, 2)
    g.blit(font(20).render(name, True, (20, 120, 50)), (r.x, r.bottom + 2))
pygame.image.save(g, str(OUT / "layout_guide.png"))
print(f"{made} gabarits ecrits dans {OUT.relative_to(ROOT)}/images  +  layout_guide.png  +  images/apartment_bg_EXAMPLE_current_art.png")
