"""Decoupe la planche livingroom_LRK.png et cree les meubles du jeu.
Usage (depuis le dossier two_of_us) :  python tools/import_sprites.py
Entree : assets_src/livingroom_LRK.png et assets_src/kitchen_LRK.png   Sortie : assets/images/furniture/*.png"""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets_src", "livingroom_LRK.png")
OUT = os.path.join(ROOT, "assets", "images", "furniture")
pygame.init(); pygame.display.set_mode((1, 1))
sheet = pygame.image.load(SRC).convert_alpha()
kitchen = pygame.image.load(os.path.join(ROOT, "assets_src", "kitchen_LRK.png")).convert_alpha()

def crop(x, y, w, h, src=None):
    return (src or sheet).subsurface((x, y, w, h)).copy()

def fit(img, size, k=6):
    """Met 'img' dans un canevas transparent au ratio du jeu (size x k), pixels nets, bas-centre."""
    cw, ch = size[0] * k, size[1] * k
    f = min(cw / img.get_width(), ch / img.get_height())
    big = pygame.transform.scale(img, (max(1, int(img.get_width() * f)), max(1, int(img.get_height() * f))))
    out = pygame.Surface((cw, ch), pygame.SRCALPHA)
    out.blit(big, ((cw - big.get_width()) // 2, ch - big.get_height()))
    return out

def save(name, img):
    os.makedirs(OUT, exist_ok=True)
    pygame.image.save(img, os.path.join(OUT, name + ".png")); print("ok", name)

# --- table a manger + 2 chaises sur les cotes : 128x50
table = crop(16, 160, 48, 32)
chair_l = crop(256, 144, 16, 32)   # chaise de gauche (regarde vers la droite)
chair_r = crop(224, 144, 16, 32)   # chaise de droite (regarde vers la gauche)
dining = pygame.Surface((80, 32), pygame.SRCALPHA)
dining.blit(chair_l, (0, 0)); dining.blit(table, (16, 0)); dining.blit(chair_r, (64, 0))
save("table", fit(dining, (128, 50)))
# --- cuisine : cuisiniere 42x40 et frigo 38x60
save("stove", pygame.transform.scale(crop(192, 80, 32, 42, kitchen), (42 * 6, 40 * 6)))
save("fridge", fit(crop(356, 24, 24, 56, kitchen), (38, 60)))
# --- evier + meubles du dessous : 84x40 
save("sink", pygame.transform.scale(crop(49, 80, 88, 42, kitchen), (92 * 6, 40 * 6)))
save("counter", pygame.transform.scale(crop(16, 80, 32, 42, kitchen), (40 * 6, 40 * 6)))
# TV, telephone et canapes : on garde le dessin par code du jeu (meilleur rendu).
print("Termine. Lance: python main.py")