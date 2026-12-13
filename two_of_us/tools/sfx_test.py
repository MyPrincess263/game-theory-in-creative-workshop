"""Ecoute tous les effets sonores un par un.   python tools/sfx_test.py          (ouvre une fenetre)
Fleches haut/bas ou molette : choisir | Entree / Espace : jouer | Tab : groupe suivant | Echap : quitter.
Ligne de commande sans fenetre : python tools/sfx_test.py <nom>   (joue un seul effet)"""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import pygame
import audio, sfx_catalogue as cat

pygame.init()
am = audio.AudioManager()
am.sfx_vol = 0.8
if len(sys.argv) > 1:
    am.play_sfx(sys.argv[1]); time.sleep(3); sys.exit()
scr = pygame.display.set_mode((900, 560)); pygame.display.set_caption("SFX test")
font, small = pygame.font.Font(None, 28), pygame.font.Font(None, 22)
items = cat.SFX; sel = 0; clock = pygame.time.Clock()
while True:
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            sys.exit()
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_DOWN: sel = (sel + 1) % len(items)
            elif e.key == pygame.K_UP: sel = (sel - 1) % len(items)
            elif e.key == pygame.K_TAB:
                g = items[sel][1]
                while items[sel][1] == g: sel = (sel + 1) % len(items)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                n = items[sel][0]; am.play_sfx(n.rsplit("_", 1)[0] if n.rsplit("_", 1)[-1].isdigit() else n)
        if e.type == pygame.MOUSEWHEEL: sel = (sel - e.y) % len(items)
    scr.fill((30, 24, 30))
    for k in range(-9, 10):
        i = (sel + k) % len(items); n, g, d, desc, where = items[i]
        col = (255, 196, 110) if k == 0 else (200, 190, 200)
        scr.blit(font.render(f"{n}  [{g}]", True, col), (20, 250 + k * 24))
    n, g, d, desc, where = items[sel]
    scr.blit(small.render(f"Son : {desc}", True, (255, 244, 230)), (20, 10))
    scr.blit(small.render(f"Joue : {where}", True, (255, 244, 230)), (20, 34))
    pygame.display.flip(); clock.tick(30)
