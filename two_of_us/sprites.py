"""Tout ce qui est dessine par code : visages, portraits, icones, police."""
import math
import pygame
from settings import *

CHAR_INFO = {
    "emma": {"name": "Emma", "shirt": COL_EMMA, "pants": (70, 72, 120), "hair": (112, 62, 44),
             "skin": (248, 216, 186), "long": True},
    "adam": {"name": "Adam", "shirt": COL_ADAM, "pants": (62, 62, 74), "hair": (52, 40, 40),
             "skin": (236, 200, 166), "long": False},
    "narrator": {"name": "Narrator", "shirt": (160, 128, 200), "pants": None, "hair": None,
                 "skin": None, "long": False},
}


class Fonts:
    _c = {}

    @classmethod
    def get(cls, size):
        if size not in cls._c:
            from pathlib import Path
            ttf = Path(__file__).parent / "assets" / "fonts" / "mainfont.ttf"
            cls._c[size] = pygame.font.Font(str(ttf) if ttf.exists() else None, size)
        return cls._c[size]

'''
def draw_text(surf, text, pos, size=20, color=COL_TEXT, anchor="topleft", shadow=True, max_w=None):
    font = Fonts.get(size)
    img = font.render(text, False, color)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        surf.blit(font.render(text, False, COL_INK), r.move(1, 1))
    surf.blit(img, r)
    return r
'''
def draw_text(surf, text, pos, size=20, color=COL_TEXT, anchor="topleft", shadow=True, max_w=None):
    font = Fonts.get(size)
    while max_w and size > 9 and font.size(text)[0] > max_w:
        size -= 1
        font = Fonts.get(size)
    img = font.render(text, False, color)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        surf.blit(font.render(text, False, COL_INK), r.move(1, 1))
    surf.blit(img, r)
    return r

def wrap_text(text, font, width):
    lines, cur = [], ""
    for word in text.split(" "):
        test = word if not cur else cur + " " + word
        if font.size(test)[0] <= width:
            cur = test
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def draw_heart(surf, cx, cy, size, color, outline=None):
    pts = []
    for i in range(0, 360, 12):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 34.0, cy + y * size / 34.0))
    pygame.draw.polygon(surf, color, pts)
    if outline:
        pygame.draw.polygon(surf, outline, pts, 1)


_face_cache = {}


def face_surface(key, expr, r, direction="down"):
    ck = (key, expr, r, direction)
    if ck in _face_cache:
        return _face_cache[ck]
    info = CHAR_INFO[key]
    size = 2 * r + 2
    c = size // 2
    head = pygame.Surface((size, size), pygame.SRCALPHA)
    head.fill(info["skin"])
    hair = info["hair"]
    if direction == "up":
        head.fill(hair)
    else:
        pygame.draw.rect(head, hair, (0, 0, size, int(c - r * 0.3)))
        if info["long"]:
            sw = max(1, r // 3)
            pygame.draw.rect(head, hair, (0, 0, sw, size))
            pygame.draw.rect(head, hair, (size - sw, 0, sw, size))
    mask = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), (c, c), r)
    head.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    if direction != "up":
        ink, lw = (44, 32, 36), max(1, r // 7)
        sh = {"down": 0, "left": -1, "right": 1}[direction]
        exs = [c - int(r * 0.4), c + int(r * 0.4)] if sh == 0 else [c + sh * int(r * 0.15), c + sh * int(r * 0.65)]
        ey = c + int(r * 0.1)
        mx, my, m = c + sh * int(r * 0.4), c + int(r * 0.55), max(2, int(r * 0.3))
        if expr == "blush":
            for ex in exs:
                pygame.draw.circle(head, (255, 140, 155), (ex, my - 1), max(1, r // 5))
        for ex in exs:
            pygame.draw.circle(head, ink, (ex, ey), max(1, r // 6))
        if expr in ("happy", "blush"):
            pygame.draw.lines(head, ink, False, [(mx - m, my - 1), (mx, my + m // 2 + 1), (mx + m, my - 1)], lw)
        elif expr == "sad":
            pygame.draw.lines(head, ink, False, [(mx - m, my + m // 2), (mx, my - 1), (mx + m, my + m // 2)], lw)
        elif expr == "surprised":
            pygame.draw.circle(head, ink, (mx, my), max(2, r // 4))
        else:
            pygame.draw.line(head, ink, (mx - m, my), (mx + m, my), lw)
        if expr == "angry":
            by, b = ey - max(2, r // 3), max(2, r // 5) + 1
            for ex in exs:
                if ex < c:
                    pygame.draw.line(head, ink, (ex - b, by - 1), (ex + b, by + 1), lw)
                else:
                    pygame.draw.line(head, ink, (ex - b, by + 1), (ex + b, by - 1), lw)
    _face_cache[ck] = head
    return head


def draw_face(surf, cx, cy, key, expr, r, direction="down"):
    f = face_surface(key, expr, r, direction)
    surf.blit(f, f.get_rect(center=(cx, cy)))


def draw_portrait(surf, rect, key, expr="neutral"):
    from asset_loader import assets
    img = assets.image(f"portraits/{key}_{expr}.png") or assets.image(f"portraits/{key}.png")
    if img:
        k = max(rect.w / img.get_width(), rect.h / img.get_height())
        big = pygame.transform.smoothscale(img, (max(rect.w, round(img.get_width() * k)), max(rect.h, round(img.get_height() * k))))
        area = pygame.Rect((big.get_width() - rect.w) // 2, (big.get_height() - rect.h) // 2, rect.w, rect.h)
        surf.blit(big, rect.topleft, area)
        pygame.draw.rect(surf, CHAR_INFO[key]["shirt"], rect, 2, border_radius=6)
        return
    info = CHAR_INFO[key]
    shirt = info["shirt"]
    pygame.draw.rect(surf, tuple(int(v * 0.45) for v in shirt), rect, border_radius=6)
    prev = surf.get_clip()
    surf.set_clip(rect)
    if key == "narrator":  # petit livre ouvert
        b = rect.inflate(-14, -22)
        pygame.draw.rect(surf, (245, 236, 214), b, border_radius=3)
        pygame.draw.line(surf, (160, 120, 90), (b.centerx, b.y), (b.centerx, b.bottom), 2)
        for i in range(3):
            y = b.y + 6 + i * 7
            pygame.draw.line(surf, (190, 170, 150), (b.x + 4, y), (b.centerx - 4, y))
            pygame.draw.line(surf, (190, 170, 150), (b.centerx + 4, y), (b.right - 4, y))
    else:
        pygame.draw.ellipse(surf, shirt, (rect.x + 3, rect.bottom - rect.h * 0.35, rect.w - 6, rect.h * 0.7))
        draw_face(surf, rect.centerx, rect.y + int(rect.h * 0.42), key, expr, int(rect.w * 0.3))
    surf.set_clip(prev)
    pygame.draw.rect(surf, shirt, rect, 2, border_radius=6)


def draw_icon(surf, kind, cx, cy, size, value=50):
    if kind == "love":
        draw_heart(surf, cx, cy + 1, size, COL_LOVE, (120, 30, 50))
    elif kind == "trust":
        r = max(2, size // 3)
        pygame.draw.circle(surf, COL_TRUST, (cx - r // 2 - 1, cy), r, 2)
        pygame.draw.circle(surf, COL_TRUST, (cx + r // 2 + 1, cy), r, 2)
    else:
        r = size // 2
        pygame.draw.circle(surf, (250, 215, 90), (cx, cy), r)
        pygame.draw.circle(surf, (90, 60, 30), (cx, cy), r, 1)
        pygame.draw.circle(surf, (90, 60, 30), (cx - r // 3, cy - r // 4), 1)
        pygame.draw.circle(surf, (90, 60, 30), (cx + r // 3, cy - r // 4), 1)
        k = (value - 50) / 50.0  # -1 triste ... +1 content
        my = cy + r // 3
        pygame.draw.lines(surf, (90, 60, 30), False,
                          [(cx - r // 2, my - int(k * 1.5)), (cx, my + int(k * 2.5)), (cx + r // 2, my - int(k * 1.5))])
