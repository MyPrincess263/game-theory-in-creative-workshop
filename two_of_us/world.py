"""L'appartement : decor dessine par code, meubles, collisions, deverrouillage de la cuisine."""
import math
import pygame
from settings import *
from sprites import draw_text, draw_heart
from asset_loader import assets

CC = (195, 228)                                  # centre du canape
WALL_COL = pygame.Rect(0, HUD_H, W, 68)          # mur du haut (solide)
DIV_TOP = pygame.Rect(DIVIDER_X, HUD_H, 12, DOOR_Y0 - HUD_H)
DIV_BOT = pygame.Rect(DIVIDER_X, DOOR_Y1, 12, H - DOOR_Y1)
DOOR = pygame.Rect(DIVIDER_X - 2, DOOR_Y0, 16, DOOR_Y1 - DOOR_Y0)
KITCHEN_ONLY = {"fridge", "sink", "stove", "table"}
# couleur de la lumiere selon le moment de la journee (R, G, B, alpha)
TINTS = {"morning": (255, 244, 205, 16), "noon": (255, 255, 255, 0), "afternoon": (255, 226, 160, 20),
         "evening": (255, 160, 80, 34), "night": (20, 26, 70, 70), "outage": (8, 10, 30, 178)}
CANDLE_SPOT = (518, 226)
# Taille a l'ecran (logique 640x360) des images furniture/<id>[_<etat>].png quand elle differe du rectangle de l'objet
ASSET_SIZE = {("plant", "broken"): (40, 40), ("table", None): (128, 50), ("couch", "pending"): (92, 38), ("couch", "window"): (92, 38),
              ("couch", "tv"): (38, 92), ("couch", "diagonal"): (95, 88)}
# Decor optionnel : decor/<nom>.png -> rectangle (x, y, w, h) a l'ecran. Sans image, le jeu dessine l'objet par code.
DECOR_RECT = {"popcorn": (254, 250, 26, 18), "board": (134, 256, 28, 22), "memory_box": (50, 48, 24, 20), "nook_reading": (256, 94, 42, 34),
              "nook_desk": (260, 100, 36, 22), "nook_shared": (254, 94, 82, 34), "essentials": (438, 58, 32, 22), "basics": (538, 56, 12, 22),
              "fresh": (602, 62, 38, 16), "cake": (478, 232, 22, 14), "candles": (492, 211, 52, 20), "blanket": (0, 0, 40, 20),
              "dishes_few": (466, 44, 96, 64), "dishes_dirty": (466, 44, 96, 64), "dishes_mountain": (466, 36, 96, 72)}


class Furn:
    def __init__(self, fid, name, kind, rect, col=None, dynamic=False, reach=None):
        self._reach = pygame.Rect(reach) if reach else None
        self.id, self.name, self.kind = fid, name, kind
        self.rect = pygame.Rect(rect)
        self.col = pygame.Rect(col) if col else None
        self.dynamic = dynamic
        self.state = None

    @property
    def reach(self):
        if self._reach:
            return self._reach
        r = self.rect
        return pygame.Rect(r.x - 20, r.y - 10, r.w + 40, r.h + 52)


class World:
    def __init__(self, state):
        self.state = state
        self.t = 0.0
        self.dishes = "dirty"
        self.temp = 18
        self.time = "evening"
        self.tint_cur = list(TINTS["evening"])
        self.kitchen_dark = 1.0
        self.revealing = False
        self.furn = [
            Furn("window", "Window", "window", (150, 62, 80, 46)),
            Furn("bookshelf", "Bookshelf", "bookshelf", (40, 62, 66, 52)),
            Furn("thermostat", "Thermostat", "thermostat", (338, 80, 16, 24), reach=(296, 118, 80, 30)),
            Furn("tv", "TV", "tv", (8, 158, 30, 76), col=(8, 176, 28, 56), dynamic=True),
            Furn("plant", "Plant", "plant", (328, 128, 28, 40), col=(332, 154, 20, 12), dynamic=True, reach=(296, 150, 70, 50)),
            Furn("boxes", "Moving boxes", "boxes", (36, 288, 66, 50), col=(36, 308, 66, 30), dynamic=True),
            Furn("couch", "Couch", "couch", (150, 210, 92, 38), dynamic=True),
            Furn("fridge", "Fridge", "fridge", (396, 58, 38, 60)),
            Furn("sink", "Sink", "sink", (466, 76, 92, 40)),
            Furn("stove", "Stove", "stove", (558, 76, 42, 40)),
            Furn("table", "Dining table", "table", (470, 215, 96, 50), col=(476, 232, 84, 32), dynamic=True),
            Furn("door", "Kitchen door", "door", DOOR),
            Furn("calendar", "Calendar", "calendar", (252, 68, 34, 40)),
            Furn("photo", "Photo frame", "photo", (112, 74, 20, 26)),
            Furn("sideboard", "Drawers", "drawers", (290, 316, 62, 34), col=(290, 330, 62, 18), dynamic=True),
            Furn("phone", "Side table (phone)", "phone", (300, 200, 28, 26), col=(302, 214, 24, 10), dynamic=True),
        ]
        self.get("plant").state = "ok"
        self.get("boxes").state = "3"
        self.set_state("couch", "pending")
        self._couch_cache = {}
        self.bg = self._build_bg()

    # ---------- logique ----------
    def get(self, fid):
        return next(f for f in self.furn if f.id == fid)

    def interactive(self, f):
        if f.id == "boxes":
            return f.state != "0"
        if f.id == "door":
            return "kitchen" not in self.state.unlocked
        if f.id in KITCHEN_ONLY:
            return "kitchen" in self.state.unlocked
        return True

    def set_state(self, fid, state):
        if fid == "dishes":
            self.dishes = state
            return
        if fid == "temp":
            self.temp = int(state)
            return
        if fid == "time":
            self.time = state
            return
        f = self.get(fid)
        f.state = state
        if fid == "couch":
            w, h = {"pending": (92, 38), "window": (92, 38), "tv": (38, 92), "diagonal": (80, 80)}[state]
            f.rect = pygame.Rect(0, 0, w, h)
            f.rect.center = CC
            f.col = f.rect.inflate(-4, -12)

    def unlock(self, room):
        self.state.unlocked.add(room)
        self.revealing = True

    def solids(self):
        rs = [WALL_COL, DIV_TOP, DIV_BOT] + [f.col for f in self.furn if f.col and not (f.id == "boxes" and f.state == "0")]
        if "kitchen" not in self.state.unlocked:
            rs.append(DOOR)
        return rs

    def move(self, ent, dx, dy):
        solids = self.solids()
        ent.x += dx
        if ent.feet().collidelist(solids) != -1:
            ent.x -= dx
        ent.y += dy
        if ent.feet().collidelist(solids) != -1:
            ent.y -= dy
        ent.x = max(10, min(W - 10, ent.x))
        ent.y = max(128, min(H - 6, ent.y))

    def update(self, dt):
        self.t += dt
        tgt = TINTS.get(self.time, TINTS["evening"])
        for i in range(4):
            self.tint_cur[i] += (tgt[i] - self.tint_cur[i]) * min(1.0, dt * 1.6)
        if self.revealing:
            self.kitchen_dark = max(0.0, self.kitchen_dark - dt / 1.4)
            if self.kitchen_dark <= 0:
                self.revealing = False
        elif "kitchen" not in self.state.unlocked:
            self.kitchen_dark = 1.0

    # ---------- dessin : decor fixe ----------
    def _build_bg(self):
        img = assets.image("apartment_bg.png")
        self.custom_bg = img is not None
        if img:
            return pygame.transform.smoothscale(img, (W, H))
        s = pygame.Surface((W, H))
        s.fill(COL_BG)
        # murs
        pygame.draw.rect(s, COL_WALL, (0, HUD_H, DIVIDER_X, WALL_BOTTOM - HUD_H))
        for x in range(0, DIVIDER_X, 24):
            pygame.draw.line(s, (228, 194, 168), (x, HUD_H), (x, WALL_BOTTOM - 16))
        pygame.draw.rect(s, (200, 160, 132), (0, WALL_BOTTOM - 16, DIVIDER_X, 16))
        pygame.draw.line(s, (170, 130, 104), (0, WALL_BOTTOM - 16), (DIVIDER_X, WALL_BOTTOM - 16), 2)
        pygame.draw.rect(s, COL_KITCHEN_WALL, (DIVIDER_X + 12, HUD_H, W - DIVIDER_X - 12, WALL_BOTTOM - HUD_H))
        pygame.draw.rect(s, (150, 180, 156), (DIVIDER_X + 12, WALL_BOTTOM - 16, W - DIVIDER_X - 12, 16))
        # sols
        pygame.draw.rect(s, COL_FLOOR, (0, WALL_BOTTOM, DIVIDER_X, H - WALL_BOTTOM))
        for i, y in enumerate(range(WALL_BOTTOM, H, 16)):
            pygame.draw.line(s, COL_FLOOR_DARK, (0, y), (DIVIDER_X, y))
            for x in range((i * 37) % 80, DIVIDER_X, 80):
                pygame.draw.line(s, COL_FLOOR_DARK, (x, y), (x, y + 15))
        for ty in range(WALL_BOTTOM, H, 16):
            for tx in range(DIVIDER_X + 12, W, 16):
                c = COL_TILE_A if ((tx // 16 + ty // 16) % 2 == 0) else COL_TILE_B
                pygame.draw.rect(s, c, (tx, ty, 16, 16))
        pygame.draw.line(s, (120, 80, 56), (0, WALL_BOTTOM), (W, WALL_BOTTOM), 3)
        # lumiere de la fenetre
        glow = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(glow, (255, 240, 170, 55), [(150, 112), (230, 112), (275, 190), (190, 190)])
        s.blit(glow, (0, 0))
        # tapis
        pygame.draw.rect(s, (150, 74, 76), (110, 170, 170, 110), border_radius=10)
        pygame.draw.rect(s, (200, 130, 118), (118, 178, 154, 94), 3, border_radius=8)
        pygame.draw.rect(s, (226, 190, 150), (132, 192, 126, 66), 1, border_radius=6)
        # murs separateurs (cote + haut)
        for r in (DIV_TOP, DIV_BOT):
            pygame.draw.rect(s, COL_WALL_DARK, r)
            pygame.draw.line(s, (232, 204, 180), (r.x, r.y), (r.x, r.bottom))
        # meubles muraux et cuisine
        for f in self.furn:
            if not f.dynamic and f.id != "door":
                img = assets.scaled(f"furniture/{f.id}.png", f.rect.size)
                if img:
                    s.blit(img, f.rect)
                else:
                    getattr(self, "_d_" + f.kind)(s, f)
        for x, w in ((434, 32), (600, 40)):
            self._counter(s, x, w)
        return s

    def _counter(self, s, x, w):
        img = assets.scaled("furniture/counter.png", (w, 40))
        if img:
            s.blit(img, (x, 76))
            return
        pygame.draw.rect(s, (236, 232, 222), (x, 78, w, 10))
        pygame.draw.rect(s, (120, 150, 170), (x, 88, w, 28))
        pygame.draw.rect(s, (90, 120, 140), (x, 88, w, 28), 1)
        pygame.draw.circle(s, (230, 230, 230), (x + w // 2, 102), 2)

    def _d_window(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (214, 120, 130), (r.x - 12, r.y - 4, 12, r.h + 8))
        pygame.draw.rect(s, (214, 120, 130), (r.right, r.y - 4, 12, r.h + 8))
        pygame.draw.rect(s, (250, 244, 232), r.inflate(6, 6), border_radius=3)
        pygame.draw.rect(s, (150, 205, 240), r)
        pygame.draw.circle(s, (255, 236, 150), (r.right - 18, r.y + 14), 7)
        pygame.draw.ellipse(s, (255, 255, 255), (r.x + 8, r.y + 24, 30, 10))
        pygame.draw.line(s, (250, 244, 232), (r.centerx, r.y), (r.centerx, r.bottom), 3)
        pygame.draw.line(s, (250, 244, 232), (r.x, r.centery), (r.right, r.centery), 2)

    def _d_bookshelf(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (112, 74, 46), r, border_radius=3)
        cols = [(200, 80, 80), (80, 140, 200), (230, 190, 80), (110, 170, 110), (170, 110, 190)]
        for row in range(3):
            y = r.y + 4 + row * 16
            pygame.draw.rect(s, (80, 52, 34), (r.x + 3, y, r.w - 6, 14))
            x = r.x + 5
            for k in range(8):
                w = 4 + (k * 3 + row) % 3
                if x + w > r.right - 4:
                    break
                pygame.draw.rect(s, cols[(k + row * 2) % 5], (x, y + 2 + (k % 2), w, 12 - (k % 2)))
                x += w + 1

    def _d_thermostat(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (240, 240, 236), r, border_radius=3)
        pygame.draw.rect(s, (150, 150, 150), r, 1, border_radius=3)
        pygame.draw.rect(s, (60, 110, 80), (r.x + 2, r.y + 3, r.w - 4, 8))
        draw_text(s, str(self.temp), (r.centerx, r.y + 7), 12, (190, 255, 200), "center", False)
        pygame.draw.circle(s, (200, 90, 80), (r.centerx, r.y + 17), 2)

    def _d_fridge(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (232, 238, 240), r, border_radius=4)
        pygame.draw.rect(s, (150, 160, 166), r, 1, border_radius=4)
        pygame.draw.line(s, (150, 160, 166), (r.x, r.y + 22), (r.right, r.y + 22))
        pygame.draw.rect(s, (130, 140, 146), (r.right - 8, r.y + 8, 3, 10))
        pygame.draw.rect(s, (130, 140, 146), (r.right - 8, r.y + 28, 3, 16))
        pygame.draw.rect(s, (240, 200, 90), (r.x + 6, r.y + 30, 10, 10))   # aimant / post-it

    def _d_sink(self, s, f):
        r = f.rect
        self._counter(s, r.x, r.w)
        pygame.draw.rect(s, (170, 180, 190), (r.x + 8, r.y + 4, r.w - 16, 22), border_radius=4)
        pygame.draw.rect(s, (110, 120, 130), (r.x + 8, r.y + 4, r.w - 16, 22), 1, border_radius=4)
        pygame.draw.line(s, (90, 100, 110), (r.centerx, r.y - 2), (r.centerx, r.y + 6), 3)

    def _d_stove(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (90, 90, 96), (r.x, r.y + 2, r.w, r.h - 2))
        for bx, by in ((10, 10), (30, 10), (10, 24), (30, 24)):
            pygame.draw.circle(s, (40, 40, 44), (r.x + bx, r.y + by), 6)
            pygame.draw.circle(s, (120, 60, 50), (r.x + bx, r.y + by), 6, 1)

    def _d_calendar(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (250, 248, 240), r, border_radius=2)
        pygame.draw.rect(s, (200, 70, 70), (r.x, r.y, r.w, 8), border_top_left_radius=2, border_top_right_radius=2)
        for i, d in enumerate(("FRI", "SAT", "SUN")):
            y = r.y + 12 + i * 9
            draw_text(s, d, (r.x + 3, y), 11, (70, 60, 60), "topleft", False)
            pygame.draw.line(s, (200, 195, 185), (r.x + 2, y + 8), (r.right - 3, y + 8))
        pygame.draw.line(s, (240, 190, 60), (r.right - 12, r.bottom - 8), (r.right - 5, r.bottom - 8), 2)
        pygame.draw.line(s, (240, 190, 60), (r.right - 8, r.bottom - 12), (r.right - 8, r.bottom - 4), 2)
        pygame.draw.rect(s, (150, 130, 120), r, 1, border_radius=2)

    def _d_photo(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (130, 90, 58), r.inflate(4, 4), border_radius=2)
        pygame.draw.rect(s, (176, 206, 230), r)
        pygame.draw.circle(s, (236, 120, 150), (r.x + 7, r.y + 12), 3)
        pygame.draw.circle(s, (90, 140, 210), (r.x + 13, r.y + 12), 3)
        pygame.draw.arc(s, (200, 80, 80), (r.x + 3, r.y + 3, 14, 12), 0, 3.14, 2)

    def _d_drawers(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (96, 62, 40), (r.x + 2, r.y + 6, r.w - 4, r.h - 6), border_radius=3)
        pygame.draw.rect(s, (150, 104, 68), (r.x, r.y, r.w, r.h - 8), border_radius=4)
        for dx in (6, r.w // 2 + 3):
            pygame.draw.rect(s, (120, 80, 52), (r.x + dx, r.y + 4, r.w // 2 - 9, r.h - 18), 1)
            pygame.draw.circle(s, (240, 200, 90), (r.x + dx + (r.w // 2 - 9) // 2, r.y + 12), 2)
        pygame.draw.rect(s, (226, 190, 120), (r.x + 8, r.y - 5, 12, 6))     # petite boite posee dessus

    def _d_phone(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (110, 76, 48), (r.centerx - 2, r.y + 12, 4, r.h - 14))
        pygame.draw.ellipse(s, (170, 120, 76), (r.x, r.y + 6, r.w, 12))
        pygame.draw.rect(s, (30, 30, 36), (r.x + 8, r.y + 4, 9, 6), border_radius=1)
        if self.t % 2.4 < 1.0:
            pygame.draw.rect(s, (120, 220, 255), (r.x + 9, r.y + 5, 7, 4))

    # ---------- dessin : meubles dynamiques ----------
    def _img(self, f):
        key = f"furniture/{f.id}_{f.state}.png" if f.state else f"furniture/{f.id}.png"
        return assets.image(key) or assets.image(f"furniture/{f.id}.png")

    def draw_item(self, s, f):
        if f.id == "boxes" and f.state == "0":
            return
        img = assets.scaled(f"furniture/{f.id}_{f.state}.png", self._asset_size(f)) if f.state else None
        img = img or assets.scaled(f"furniture/{f.id}.png", self._asset_size(f))
        if img:
            if f.id == "couch":
                s.blit(img, img.get_rect(center=(f.rect.centerx, f.rect.centery -20)))
                self._couch_extras(s, f)
            else:
                s.blit(img, img.get_rect(midbottom=f.rect.midbottom))
                if f.id == "table":
                    self._table_extras(s, f)
            return
        getattr(self, "_d_" + f.kind)(s, f)

    def _asset_size(self, f):
        return ASSET_SIZE.get((f.id, f.state)) or ASSET_SIZE.get((f.id, None)) or f.rect.size

    def _di(self, s, name, rect=None, center=None):
        """Dessine decor/<name>.png si le fichier existe (renvoie True), sinon False -> dessin par code."""
        rect = pygame.Rect(rect or DECOR_RECT[name])
        img = assets.scaled(f"decor/{name}.png", rect.size)
        if not img:
            return False
        if center:
            rect.center = center
        s.blit(img, rect)
        return True

    def _couch_extras(self, s, f):
        if "deco_blanket" in self.state.flags and f.state != "pending" and not self._di(s, "blanket", center=f.rect.center):
            cx, cy = f.rect.center
            pygame.draw.rect(s, (214, 170, 90), (cx - 15, cy - 6, 30, 13), border_radius=3)
            pygame.draw.line(s, (240, 210, 140), (cx - 11, cy - 2), (cx + 11, cy - 2))

    def _table_extras(self, s, f):
        r, fl = f.rect, self.state.flags
        if "bought_treats" in fl and not self._di(s, "cake"):
            pygame.draw.rect(s, (250, 226, 214), (r.x + 8, r.y + 22, 18, 9), border_radius=2)
            pygame.draw.rect(s, (200, 90, 110), (r.x + 8, r.y + 20, 18, 4), border_radius=2)
        if "deco_candles" in fl and not self._di(s, "candles"):
            for cx in (r.centerx - 22, r.centerx + 20):
                pygame.draw.rect(s, (250, 242, 220), (cx, r.y + 2, 4, 12))
                fh = 4 + int(1.5 * math.sin(self.t * 9 + cx))
                pygame.draw.polygon(s, (255, 190, 70), [(cx - 1, r.y + 2), (cx + 5, r.y + 2), (cx + 2, r.y + 2 - fh - 2)])

    def _couch_surface(self, state):
        if state in self._couch_cache:
            return self._couch_cache[state]
        body, dark, cush = (170, 90, 100), (136, 68, 82), (198, 114, 122)
        up = pygame.Surface((92, 38), pygame.SRCALPHA)
        pygame.draw.rect(up, dark, (0, 24, 92, 14), border_radius=4)          # dossier en bas = regarde vers le haut
        pygame.draw.rect(up, body, (0, 6, 12, 32), border_radius=4)
        pygame.draw.rect(up, body, (80, 6, 12, 32), border_radius=4)
        pygame.draw.rect(up, cush, (12, 6, 34, 18), border_radius=3)
        pygame.draw.rect(up, cush, (46, 6, 34, 18), border_radius=3)
        if state == "pending":
            surf = pygame.transform.flip(up, False, True)                     # tourne vers le bas (face au mur du bas)
        elif state == "window":
            surf = up
        elif state == "tv":
            surf = pygame.transform.rotate(up, 90)                             # regarde vers la gauche (TV)
        else:
            surf = pygame.transform.rotate(up, 40)                             # compromis : en diagonale
        self._couch_cache[state] = surf
        return surf

    def _d_couch(self, s, f):
        surf = self._couch_surface(f.state)
        s.blit(surf, surf.get_rect(center=f.rect.center))
        self._couch_extras(s, f)
        if f.state == "pending":   # encore sous plastique
            wrap = pygame.Surface(f.rect.size, pygame.SRCALPHA)
            wrap.fill((210, 235, 255, 70))
            pygame.draw.line(wrap, (255, 255, 255, 140), (4, 3), (f.rect.w - 10, f.rect.h - 4), 2)
            s.blit(wrap, f.rect)

    def _d_tv(self, s, f):
        r = f.rect
        pygame.draw.rect(s, (110, 76, 48), (r.x, r.y + 14, r.w - 6, r.h - 14), border_radius=3)
        pygame.draw.rect(s, (28, 28, 34), (r.x + 4, r.y, 12, r.h - 18), border_radius=2)
        g = int(150 + 40 * math.sin(self.t * 3))
        pygame.draw.rect(s, (70, g, 215), (r.x + 14, r.y + 4, 8, r.h - 26))

    def _d_plant(self, s, f):
        r = f.rect
        st = f.state
        if st == "broken":
            pygame.draw.ellipse(s, (96, 66, 44), (r.x - 2, r.bottom - 8, 34, 9))            # terre renversee
            pygame.draw.polygon(s, (170, 96, 64), [(r.x + 2, r.bottom - 6), (r.x + 18, r.bottom - 16),
                                                   (r.x + 24, r.bottom - 4), (r.x + 8, r.bottom)])
            pygame.draw.line(s, (90, 50, 36), (r.x + 12, r.bottom - 12), (r.x + 16, r.bottom - 5), 1)
            for dx, dy in ((-4, -6), (26, -4), (10, -12)):
                pygame.draw.circle(s, (70, 130, 78), (r.x + dx + 8, r.bottom + dy), 5)
            return
        pygame.draw.polygon(s, (170, 96, 64), [(r.x + 4, r.bottom - 14), (r.right - 4, r.bottom - 14),
                                               (r.right - 8, r.bottom), (r.x + 8, r.bottom)])
        if st == "mended":
            pygame.draw.line(s, (240, 236, 220), (r.x + 6, r.bottom - 8), (r.right - 6, r.bottom - 8), 2)
        droop = 7 if st == "droopy" else 0
        leaf = (150, 160, 80) if st == "droopy" else (80, 160, 90)
        edge = (110, 110, 56) if st == "droopy" else (56, 120, 70)
        for dx, dy, rad in ((14, 14, 9), (6, 20, 7), (22, 20, 7), (14, 6, 7)):
            pygame.draw.circle(s, leaf, (r.x + dx, r.y + dy + droop), rad)
            pygame.draw.circle(s, edge, (r.x + dx, r.y + dy + droop), rad, 1)
        if st == "mended":
            pygame.draw.circle(s, (250, 150, 180), (r.x + 14, r.y + 2), 3)

    def _d_boxes(self, s, f):
        r = f.rect
        n = int(f.state or "3")
        for bx, by, bw, bh in ((0, 20, 36, 30), (30, 24, 34, 26), (10, 0, 34, 24))[:n]:
            b = pygame.Rect(r.x + bx, r.y + by, bw, bh)
            pygame.draw.rect(s, (196, 152, 100), b)
            pygame.draw.rect(s, (150, 112, 70), b, 1)
            pygame.draw.line(s, (226, 200, 150), (b.centerx, b.y), (b.centerx, b.y + 6), 3)
        if n >= 2:
            draw_text(s, "FRAGILE", (r.x + 4, r.y + 38), 11, (150, 40, 40), "topleft", False)

    def _d_table(self, s, f):
        r = f.rect
        for cx in (r.x - 16, r.right + 4):
            pygame.draw.rect(s, (130, 90, 58), (cx, r.y + 12, 12, 22), border_radius=3)
        pygame.draw.rect(s, (96, 62, 40), (r.x + 4, r.y + 10, r.w - 8, r.h - 6), border_radius=4)
        pygame.draw.rect(s, (170, 120, 76), (r.x, r.y, r.w, r.h - 10), border_radius=6)
        pygame.draw.rect(s, (200, 150, 100), (r.x, r.y, r.w, r.h - 10), 2, border_radius=6)
        pygame.draw.circle(s, (230, 120, 80), (r.centerx, r.y + 18), 6)        # bol de fruits
        pygame.draw.circle(s, (250, 210, 90), (r.centerx + 7, r.y + 20), 5)
        for px in (r.x + 12, r.right - 28):
            pygame.draw.ellipse(s, (245, 245, 250), (px, r.y + 14, 16, 8))     # assiettes du diner
        self._table_extras(s, f)

    def _d_door(self, s, f):
        r = f.rect
        if "kitchen" in self.state.unlocked:
            pygame.draw.rect(s, (96, 66, 44), (r.x, r.y - 3, r.w, 3))
            return
        pygame.draw.rect(s, (130, 88, 56), r, border_radius=2)
        pygame.draw.rect(s, (100, 66, 40), (r.x + 2, r.y + 6, r.w - 4, 26), 1)
        pygame.draw.rect(s, (100, 66, 40), (r.x + 2, r.y + 36, r.w - 4, 26), 1)
        pygame.draw.circle(s, (240, 200, 90), (r.x + 4, r.centery), 2)
        pygame.draw.rect(s, (196, 152, 100), (r.x - 10, r.centery + 6, 20, 14))   # carton devant la porte

    def _plates(self, s, x, y, n):
        for i in range(n):
            py = y - i * 3
            pygame.draw.ellipse(s, (245, 245, 250), (x, py, 18, 7))
            pygame.draw.ellipse(s, (205, 210, 228), (x + 3, py + 2, 12, 3))

    def draw_dishes(self, s):
        if "kitchen" not in self.state.unlocked or self.dishes == "clean":
            return
        if self._di(s, "dishes_" + self.dishes) if self.dishes != "clean" else False:
            return
        if self.dishes == "few":
            self._plates(s, 526, 76, 3)
            self._plates(s, 478, 88, 1)
        elif self.dishes == "dirty":
            self._plates(s, 526, 76, 5)
            self._plates(s, 478, 88, 2)
        else:  # "mountain" : personne n'a lave
            self._plates(s, 524, 80, 10)
            self._plates(s, 534, 86, 6)
            self._plates(s, 476, 90, 5)
            self._plates(s, 490, 94, 4)
            pygame.draw.circle(s, (90, 90, 96), (448, 80), 8)       # une casserole
            for i in range(3):
                fx = 504 + 12 * math.sin(self.t * 3 + i * 2)
                fy = 58 + 6 * math.cos(self.t * 4 + i)
                pygame.draw.circle(s, (60, 60, 60), (int(fx), int(fy)), 1)  # mouches

    def _decor(self, s):
        fl = self.state.flags
        if "deco_popcorn" in fl and not self._di(s, "popcorn"):
            pygame.draw.ellipse(s, (240, 240, 245), (256, 258, 22, 10))
            for dx in (-6, -1, 4, 8):
                pygame.draw.circle(s, (255, 236, 160), (267 + dx, 257), 3)
        if "deco_board" in fl and not self._di(s, "board"):
            pygame.draw.rect(s, (200, 150, 90), (136, 258, 24, 18))
            for i in range(4):
                for j in range(4):
                    if (i + j) % 2:
                        pygame.draw.rect(s, (90, 60, 40), (138 + i * 5, 260 + j * 4, 5, 4))
        if "deco_memory_box" in fl and not self._di(s, "memory_box"):
            pygame.draw.rect(s, (226, 190, 140), (52, 54, 20, 12), border_radius=2)
            pygame.draw.line(s, (200, 70, 80), (62, 54), (62, 66), 2)
            draw_heart(s, 62, 52, 9, COL_LOVE, (120, 30, 50))
        nook = [k for k in ("deco_nook_reading", "deco_nook_desk", "deco_nook_shared") if k in fl]
        if nook and self._di(s, nook[0][5:]):
            pass
        elif nook:
            k = nook[0]
            if k in ("deco_nook_reading", "deco_nook_shared"):
                pygame.draw.rect(s, (150, 90, 120), (258, 108, 26, 18), border_radius=5)
                pygame.draw.rect(s, (190, 130, 150), (262, 104, 18, 10), border_radius=4)
                pygame.draw.line(s, (90, 70, 60), (292, 126), (292, 100), 2)
                pygame.draw.circle(s, (255, 230, 150), (292, 98), 4)
            if k in ("deco_nook_desk", "deco_nook_shared"):
                x0 = 298 if k == "deco_nook_shared" else 262
                pygame.draw.rect(s, (130, 92, 60), (x0, 112, 30, 8))
                pygame.draw.rect(s, (60, 64, 80), (x0 + 8, 104, 14, 8))
        if "kitchen" in self.state.unlocked:
            if "bought_essentials" in fl and not self._di(s, "essentials"):
                pygame.draw.rect(s, (240, 244, 250), (440, 64, 8, 14))
                pygame.draw.rect(s, (80, 130, 200), (440, 64, 8, 4))
                pygame.draw.ellipse(s, (226, 190, 120), (452, 70, 16, 8))
            if "bought_basics" in fl and not self._di(s, "basics"):
                pygame.draw.rect(s, (110, 190, 170), (540, 66, 7, 12), border_radius=2)
                pygame.draw.rect(s, (230, 90, 80), (541, 62, 5, 5))
            if "bought_fresh" in fl and not self._di(s, "fresh"):
                for i, c in enumerate(((220, 80, 70), (250, 190, 70), (110, 180, 90))):
                    pygame.draw.circle(s, c, (606 + i * 9, 74), 5)

    def draw_back(self, s):
        s.blit(self.bg, (0, 0))
        if not self.custom_bg:
            th = self.get("thermostat")
            if assets.image("furniture/thermostat.png"):
                draw_text(s, str(self.temp), (th.rect.centerx, th.rect.y + 7), 12, (190, 255, 200), "center", False)
            else:
                self._d_thermostat(s, th)
        self._d_door(s, self.get("door"))
        self.draw_dishes(s)
        self._decor(s)

    def _glow(self, s, x, y, r):
        g = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        for i in range(8, 0, -1):
            pygame.draw.circle(g, (255, 190, 90, 16), (r, r), int(r * i / 8))
        s.blit(g, (x - r, y - r))

    def draw_highlight(self, s, f):
        pulse = 0.5 + 0.5 * math.sin(self.t * 6)
        col = (255, int(200 + 40 * pulse), 120)
        pygame.draw.rect(s, col, f.rect.inflate(4, 4), 1, border_radius=4)

    def draw_front(self, s):
        if self.tint_cur[3] > 1:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill(tuple(int(v) for v in self.tint_cur))
            s.blit(ov, (0, 0))
        if self.time == "outage":
            self._glow(s, *CANDLE_SPOT, 120)
        if self.kitchen_dark > 0.01:
            ov = pygame.Surface((W - DIVIDER_X - 12, H - HUD_H), pygame.SRCALPHA)
            ov.fill((20, 14, 22, int(222 * self.kitchen_dark)))
            s.blit(ov, (DIVIDER_X + 12, HUD_H))
            if self.kitchen_dark > 0.6:
                draw_text(s, "Kitchen", (DIVIDER_X + 12 + 126, 190), 26, (200, 190, 200), "center")
                draw_text(s, "(not unpacked yet)", (DIVIDER_X + 12 + 126, 212), 18, (170, 160, 170), "center")
