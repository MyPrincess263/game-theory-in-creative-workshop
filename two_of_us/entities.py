"""Personnages (Emma = joueur, Adam = partenaire controle par le jeu)."""
import math
import random
import pygame
from settings import *
from sprites import CHAR_INFO, draw_face
from asset_loader import assets


class Character:
    SPEED = 72

    def __init__(self, key, x, y):
        self.key = key
        self.x, self.y = float(x), float(y)
        self.dir = "down"
        self.moving = False
        self.t = random.random() * 5
        self.expr = "neutral"
        self.override = None
        self.emote_expr, self.emote_t = None, 0.0
        self.target = None
        self.home = (x, y)
        self.wander_t = random.uniform(2, 5)
        self._moved = False
        self.route = []

    def feet(self):
        return pygame.Rect(int(self.x) - 6, int(self.y) - 8, 12, 8)

    def walk_to(self, x, y):
        """Marche vers (x, y). Si on change de piece, on passe d'abord par la porte (au lieu de traverser le mur)."""
        self.route = []
        if (self.x < DIVIDER_X) != (x < DIVIDER_X):
            side = (DIVIDER_X - 16, 285) if self.x < DIVIDER_X else (DIVIDER_X + 30, 285)
            other = (DIVIDER_X + 30, 285) if self.x < DIVIDER_X else (DIVIDER_X - 16, 285)
            self.target = side
            self.route = [other, (x, y)]
        else:
            self.target = (x, y)

    def set_expr(self, e):
        self.override = None if e == "neutral" else e

    def emote(self, e, secs=2.5):
        self.emote_expr, self.emote_t = e, secs

    def control(self, dt, keys, world):
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a] or keys[pygame.K_q])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w] or keys[pygame.K_z])
        if dx or dy:
            n = math.hypot(dx, dy)
            world.move(self, dx / n * self.SPEED * dt, dy / n * self.SPEED * dt)
            self.dir = ("right" if dx > 0 else "left") if abs(dx) >= abs(dy) and dx else ("down" if dy > 0 else "up")
            self._moved = True

    def update(self, dt, world, base_expr="neutral", wander=False):
        self.t += dt
        self.emote_t = max(0.0, self.emote_t - dt)
        self.expr = self.emote_expr if self.emote_t > 0 else (self.override or base_expr)
        if self.target:
            tx, ty = self.target
            vx, vy = tx - self.x, ty - self.y
            dist = math.hypot(vx, vy)
            step = self.SPEED * 1.25 * dt
            if dist <= step:
                self.x, self.y, self.target = tx, ty, None
                self.home = (tx, ty)
                self.moving = False
                if self.route:
                    self.target = self.route.pop(0)
                    self.moving = True
            else:
                self.x += vx / dist * step
                self.y += vy / dist * step
                self.dir = ("right" if vx > 0 else "left") if abs(vx) >= abs(vy) else ("down" if vy > 0 else "up")
                self.moving = True
        else:
            self.moving = self._moved
            if wander:
                self.wander_t -= dt
                if self.wander_t <= 0:
                    self.wander_t = random.uniform(3, 7)
                    hx, hy = self.home
                    px, py = hx + random.uniform(-40, 40), hy + random.uniform(-25, 25)
                    ok = True
                    for k in range(1, 6):   # on verifie le chemin
                        r = pygame.Rect(0, 0, 12, 8)
                        r.midbottom = (self.x + (px - self.x) * k / 5, self.y + (py - self.y) * k / 5)
                        if r.collidelist(world.solids()) != -1 or not (10 < r.centerx < DIVIDER_X - 14 or r.centerx > DIVIDER_X + 20):
                            ok = False
                    if ok and 130 < py < 350:
                        self.target = (px, py)
                        self.home = (hx, hy)   # le "domicile" ne bouge pas
        self._moved = False

    def draw(self, s):
        x, y = int(self.x), int(self.y)
        sheet = assets.sheet(self.key)
        if sheet:                               # vrais sprites si fournis
            frames = sheet[self.dir]
            f = frames[1 + int(self.t * 8) % 3] if self.moving else frames[0]
            s.blit(f, f.get_rect(midbottom=(x, y)))
            return
        info = CHAR_INFO[self.key]
        pygame.draw.ellipse(s, COL_SHADOW, (x - 10, y - 3, 20, 7))
        ph = math.sin(self.t * 14) if self.moving else 0
        lift = lambda v: int(2 * max(0, v))
        for lx, v in ((x - 5, ph), (x + 1, -ph)):
            pygame.draw.rect(s, info["pants"], (lx, y - 8 - lift(v), 4, 8))
            pygame.draw.rect(s, (40, 30, 30), (lx, y - 2 - lift(v), 4, 2))
        bob = 0 if self.moving else int(math.sin(self.t * 3) * 0.8 + 0.8)
        if info["long"] and self.dir != "down":
            pygame.draw.rect(s, info["hair"], (x - 7, y - 26 + bob, 14, 12))
        pygame.draw.rect(s, info["shirt"], (x - 7, y - 20 + bob, 14, 13), border_radius=3)
        swing = int(ph * 2)
        pygame.draw.rect(s, info["skin"], (x - 9, y - 18 + bob + swing, 3, 8))
        pygame.draw.rect(s, info["skin"], (x + 6, y - 18 + bob - swing, 3, 8))
        draw_face(s, x, y - 27 + bob, self.key, self.expr, 7, self.dir)
