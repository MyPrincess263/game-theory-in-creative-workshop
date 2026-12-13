"""Petits effets visuels (coeurs, bulles, poussiere, colere...) dessines par code."""
import random
import pygame
from settings import *
from sprites import draw_heart, Fonts


class FX:
    def __init__(self):
        self.items = []

    def spawn(self, kind, x, y, n=1):
        for _ in range(n):
            p = {"kind": kind, "x": x + random.uniform(-10, 10), "y": y + random.uniform(-6, 4), "t": 0.0,
                 "life": random.uniform(1.0, 1.5), "vx": random.uniform(-12, 12),
                 "vy": random.uniform(-36, -18), "s": random.uniform(8, 12), "ph": random.random() * 6}
            if kind == "dust":
                p.update(vx=random.uniform(-30, 30), vy=random.uniform(-14, 6), life=0.6)
            elif kind == "anger":
                p.update(life=0.9, vy=random.uniform(-20, -8))
            self.items.append(p)

    def update(self, dt):
        for p in self.items:
            p["t"] += dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
        self.items = [p for p in self.items if p["t"] < p["life"]]

    def draw(self, s):
        for p in self.items:
            a = 1 - p["t"] / p["life"]
            x, y, k = int(p["x"]), int(p["y"]), p["kind"]
            if k == "heart":
                draw_heart(s, x, y, p["s"] * (0.6 + 0.5 * a), COL_LOVE, (120, 30, 50))
            elif k == "bubble":
                x += int(3 * pygame.math.Vector2(1, 0).rotate(p["t"] * 300 + p["ph"] * 60).x)
                pygame.draw.circle(s, (210, 236, 255), (x, y), int(p["s"] * 0.45) + 1, 1)
            elif k == "zzz":
                s.blit(Fonts.get(22).render("z", True, (190, 210, 255)), (x, y))
            elif k == "anger":
                s.blit(Fonts.get(30).render("!", True, COL_BAD), (x, y))
            elif k == "question":
                s.blit(Fonts.get(26).render("?", True, COL_ACCENT), (x, y))
            elif k == "sweat":
                pygame.draw.circle(s, (150, 200, 255), (x, y), 2)
                pygame.draw.polygon(s, (150, 200, 255), [(x - 2, y), (x + 2, y), (x, y - 5)])
            elif k == "star":
                pygame.draw.line(s, (255, 235, 130), (x - 4, y), (x + 4, y), 2)
                pygame.draw.line(s, (255, 235, 130), (x, y - 4), (x, y + 4), 2)
            elif k == "dust":
                pygame.draw.circle(s, (200, 190, 180), (x, y), int(3 + 6 * (1 - a)), 1)
