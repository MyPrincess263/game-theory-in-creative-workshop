"""Le 'cerveau' narratif d'Adam : il se promene, fait des choses, engage la conversation, est parfois occupe.
Il ne touche JAMAIS aux strategies de theorie des jeux (celles-ci vivent dans scenarios/*.py)."""
import math
import random
import pygame
from settings import *
from scenarios import talk

ACTS = [
    {"name": "shelf", "spot": (73, 136), "dir": "up", "expr": "neutral", "fx": None, "dur": (6, 10), "busy": False, "cond": lambda a: True},
    {"name": "window", "spot": (190, 134), "dir": "up", "expr": "happy", "fx": None, "dur": (5, 8), "busy": False, "cond": lambda a: True},
    {"name": "plant", "spot": (310, 150), "dir": "right", "expr": "neutral", "fx": "sweat", "dur": (4, 7), "busy": False, "cond": lambda a: True},
    {"name": "tv", "spot": (58, 196), "dir": "left", "expr": "neutral", "fx": None, "dur": (4, 7), "busy": False, "cond": lambda a: True},
    {"name": "sofa", "spot": (224, 262), "dir": "up", "expr": "happy", "fx": "zzz", "dur": (6, 10), "busy": False, "cond": lambda a: "couch_done" in a.state.flags},
    {"name": "counter", "spot": (448, 134), "dir": "up", "expr": "happy", "fx": "bubble", "dur": (6, 9), "busy": False, "cond": lambda a: "kitchen" in a.state.unlocked},
    {"name": "fridge", "spot": (415, 132), "dir": "up", "expr": "neutral", "fx": "question", "dur": (3, 5), "busy": False, "cond": lambda a: "kitchen" in a.state.unlocked},
    {"name": "phone", "spot": (302, 240), "dir": "up", "expr": "blush", "fx": None, "dur": (7, 11), "busy": True, "cond": lambda a: a.state.story.day >= 1},
    {"name": "drawers", "spot": (321, 306), "dir": "down", "expr": "blush", "fx": None, "dur": (6, 9), "busy": True, "cond": lambda a: a.state.story.day >= 1},
]


class AdamBrain:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.mode = "idle"
        self.timer = self.rng.uniform(5, 9)
        self.chat_cd = self.rng.uniform(30, 45)
        self.act = None
        self.act_t = 0.0
        self.fx_t = 0.0
        self.busy = False
        self.seen = set()

    def reset_day(self):
        self.mode, self.act, self.busy = "idle", None, False
        self.timer = 4.0
        self.chat_cd = 12.0

    @property
    def wandering(self):
        return self.mode == "idle"

    def _clear(self, a, spot):
        r = pygame.Rect(0, 0, 12, 8)
        solids = a.world.solids()
        for k in range(1, 7):
            r.midbottom = (spot[0], spot[1])
            if r.collidelist(solids) != -1:
                return False
        return True

    def update(self, dt, app):
        adam, emma = app.adam, app.emma
        if app.gen is not None:
            return
        day = app.state.story.day
        d_em = math.hypot(adam.x - emma.x, adam.y - emma.y)
        # zones : Adam reagit quand Emma entre dans une piece
        if self.mode in ("idle", "doing"):
            if "kitchen" in app.state.unlocked and emma.x > DIVIDER_X + 24 and ("kitchen", day) not in self.seen:
                self.seen.add(("kitchen", day))
                self.mode, self.busy = "idle", False
                app._start(talk.zone_kitchen)
                return
            fl = app.state.flags
            if "thermostat_done" in fl and "movie_done" not in fl and "couch_done" in fl and ("sofa", 0) not in self.seen \
                    and 150 < emma.x < 245 and 205 < emma.y < 300:
                self.seen.add(("sofa", 0))
                app._start(talk.zone_sofa)
                return
        self.chat_cd -= dt
        if self.mode == "idle":
            if d_em < 80:
                adam.dir = ("right" if emma.x > adam.x else "left") if abs(emma.x - adam.x) > abs(emma.y - adam.y) else ("down" if emma.y > adam.y else "up")
            self.timer -= dt
            if self.chat_cd <= 0 and talk.pick(app):
                self.mode = "approach"
                app.fx.spawn("anger", adam.x, adam.y - 34, 1)
                return
            if self.timer <= 0:
                self.timer = self.rng.uniform(8, 14)
                cands = [a for a in ACTS if a["cond"](app) and self._clear(app, a["spot"])]
                if day == 2:
                    cands += [a for a in cands if a["busy"]] * 2
                if cands:
                    self.act = self.rng.choice(cands)
                    adam.walk_to(*self.act["spot"])
                    self.mode = "going"
        elif self.mode == "going":
            if adam.target is None:
                self.mode = "doing"
                self.act_t = self.rng.uniform(*self.act["dur"])
                self.busy = self.act["busy"]
                adam.dir = self.act["dir"]
                self.fx_t = 0.8
        elif self.mode == "doing":
            adam.dir = self.act["dir"]
            adam.emote(self.act["expr"], 0.3)
            self.act_t -= dt
            self.fx_t -= dt
            if self.fx_t <= 0 and self.act["fx"]:
                app.fx.spawn(self.act["fx"], adam.x, adam.y - 34, 1)
                self.fx_t = 1.8
            if self.busy and d_em < 55:      # Emma s'approche : il range vite ce qu'il faisait
                self.busy = False
                adam.emote("surprised", 1.6)
                app.fx.spawn("question", adam.x, adam.y - 34, 1)
                self.act_t = 0
            if self.act_t <= 0:
                self.mode, self.busy, self.timer = "idle", False, self.rng.uniform(6, 12)
        elif self.mode == "approach":
            if adam.target is None or self.rng.random() < dt * 2:
                adam.target = None
                adam.walk_to(emma.x + (36 if emma.x < adam.x else -36), emma.y)
            if d_em < 52:
                adam.target = None
                adam.route = []
                p = talk.initiated(app)
                self.mode, self.chat_cd = "idle", self.rng.uniform(45, 70)
                if p:
                    app._start(p)
            elif self.chat_cd < -15:        # trop long : il abandonne
                self.mode, self.chat_cd = "idle", 30
