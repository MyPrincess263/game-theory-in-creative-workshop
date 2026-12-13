"""Scene principale : exploration de l'appartement + moteur de scenarios (generateurs)."""
import math
import random
from types import SimpleNamespace
import pygame
from settings import *
from scenes.base import Scene
from state import GameState, CHARS
from world import World, TINTS
from entities import Character
from sprites import draw_text
from ui import HUD, DialogueBox
from fx import FX
from scenarios import commands as C
from scenarios import intro, objects, flow
import save
from audio import sfx, dim_music
from adam_ai import AdamBrain
from sprites import draw_text, Fonts


FX_SOUND = {"heart": "heart", "anger": "anger", "question": "question", "sweat": "sweat", "star": "sparkle",
            "bubble": "bubbles", "dust": "dust", "zzz": "zzz"}


class ApartmentScene(Scene):
    def __init__(self, game, load=None):
        super().__init__(game)
        self.state = GameState()
        self.world = World(self.state)
        self.emma = Character("emma", 250, 300)
        self.adam = Character("adam", 130, 300)
        self.brain = AdamBrain()
        self.fade, self.fade_to, self.fade_speed, self.card_text = 0.0, 0.0, 1.0, ("", "")
        self.finished = False
        self.chars = {"emma": self.emma, "adam": self.adam}
        self.hud = HUD(self.state)
        self.dialogue = DialogueBox(game.audio)
        self.fx = FX()
        self.rng = random.Random()
        self.gen, self.block, self.wait_t = None, None, 0.0
        self.shake_t, self.shake_amt = 0.0, 0.0
        self.target = None
        self.flav = {}
        self._step_t = {"emma": 0.0, "adam": 0.0}
        self.canvas = pygame.Surface((W, H))
        game.audio.play_music("theme")
        if load:
            self.restore(load)
        else:
            self._start(intro.run)

    # ------------------------------------------------------------ sauvegarde
    def snapshot(self):
        w = self.world
        return {"state": self.state.to_dict(),
                "world": {"couch": w.get("couch").state, "plant": w.get("plant").state, "boxes": w.get("boxes").state,
                          "dishes": w.dishes, "temp": w.temp, "time": w.time},
                "chars": {k: [c.x, c.y] for k, c in self.chars.items()}, "flav": self.flav}

    def restore(self, data):
        self.state.load_dict(data.get("state", {}))
        w, wd = self.world, data.get("world", {})
        w.set_state("couch", wd.get("couch", "pending"))
        for fid in ("plant", "boxes"):
            if fid in wd:
                w.get(fid).state = wd[fid]
        w.dishes, w.temp = wd.get("dishes", "dirty"), wd.get("temp", 18)
        w.time = wd.get("time", "evening")
        w.tint_cur = list(TINTS[w.time])
        if "kitchen" in self.state.unlocked:
            w.kitchen_dark = 0.0
        for k, pos in data.get("chars", {}).items():
            if k in self.chars:
                self.chars[k].x, self.chars[k].y = pos
                self.chars[k].home = tuple(pos)
        self.flav = {k: int(v) for k, v in data.get("flav", {}).items()}
        self.brain.reset_day()

    # ------------------------------------------------------------ evenements
    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from scenes.menus import PauseScene
            sfx("pause")
            self.game.push(PauseScene(self.game))
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_j and self.fade < 0.05:
            from scenes.journal import JournalScene
            self.game.push(JournalScene(self.game, self.state))   # le son de page est joue par JournalScene
            return
        if self.gen is not None:
            res = self.dialogue.handle_event(e)
            if res == "next":
                self._advance(None)
            elif isinstance(res, tuple):
                self.game.audio.play_sfx("choose")
                self._advance(res[1])
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_e and self.target:
            self._interact(self.target)

    # ------------------------------------------------------------ interactions
    def _find_target(self):
        p = (self.emma.x, self.emma.y)
        best, bd = None, 1e9
        for f in self.world.furn:
            if self.world.interactive(f) and f.reach.collidepoint(p):
                d = math.hypot(f.rect.centerx - p[0], f.rect.centery - p[1])
                if d < bd:
                    best, bd = f, d
        da = math.hypot(self.adam.x - p[0], self.adam.y - p[1])
        if da < 46 and da < bd + 30:
            best = SimpleNamespace(id="adam", name="Adam", rect=pygame.Rect(int(self.adam.x) - 10, int(self.adam.y) - 34, 20, 34))
        return best

    def _interact(self, f):
        sfx("interact")
        if f.id == "adam":
            from scenarios import talk
            self._start(talk.run)
        else:
            self._start(objects.interact(self, f.id))

    # ------------------------------------------------------------ moteur de scenario
    def _start(self, fn):
        self.gen = fn(self)
        self.block = None
        self._advance(None)

    def _end(self):
        self.gen, self.block = None, None
        self.dialogue.active = False
        for c in self.chars.values():
            c.set_expr("neutral")
        self._after_scenes()
        save.save(self)
        if "finale_done" in self.state.flags and not self.finished:
            self.finished = True
            from scenes.reflection import ReflectionScene
            self.game.push(ReflectionScene(self.game, self.state))

    def _after_scenes(self):
        """Etat visible de l'appartement qui evolue avec la progression (boites qui disparaissent...)."""
        fl, boxes = self.state.flags, self.world.get("boxes")
        if "movie_done" in fl and boxes.state in ("3", "2"):
            boxes.state = "1"
            sfx("box_shuffle")
        elif "couch_done" in fl and boxes.state == "3":
            boxes.state = "2"
            sfx("box_shuffle")

    def _who(self, who):
        return list(self.chars.values()) if who == "both" else [self.chars[who]]

    def _advance(self, value):
        self.dialogue.active = False
        self.block = None
        while True:
            try:
                cmd = self.gen.send(value)
            except StopIteration:
                self._end()
                return
            value = None
            if isinstance(cmd, C.Say):
                if cmd.speaker in self.chars:
                    self.chars[cmd.speaker].set_expr(cmd.expr)
                self.dialogue.say(cmd.speaker, cmd.text, cmd.expr, cmd.voice)
                self.block = "say"
                return
            if isinstance(cmd, C.Choose):
                self.dialogue.say(cmd.speaker, cmd.text or "What do you do?", cmd.expr, cmd.voice, options=cmd.options)
                self.block = "choose"
                return
            if isinstance(cmd, C.Stat):
                self.state.change(cmd.who, cmd.stat, cmd.delta)
            elif isinstance(cmd, C.Fx):
                sfx(FX_SOUND.get(cmd.kind, ""))
                for c in self._who(cmd.who):
                    self.fx.spawn(cmd.kind, c.x, c.y - 34, cmd.count)
            elif isinstance(cmd, C.Walk):
                self.chars[cmd.who].walk_to(cmd.x, cmd.y)
                if cmd.wait:
                    self.block = "walk"
                    return
            elif isinstance(cmd, C.Face):
                for c in self._who(cmd.who):
                    c.dir = cmd.direction
            elif isinstance(cmd, C.Emote):
                for c in self._who(cmd.who):
                    c.emote(cmd.expr, cmd.seconds)
            elif isinstance(cmd, C.Furn):
                self._furn_sound(cmd.fid, cmd.state)
                self.world.set_state(cmd.fid, cmd.state)
                r = self.world.get(cmd.fid).rect if cmd.fid not in ("dishes", "temp") else \
                    (pygame.Rect(500, 90, 10, 10) if cmd.fid == "dishes" else pygame.Rect(346, 92, 4, 4))
                self.fx.spawn("dust", r.centerx, r.centery, 4)
            elif isinstance(cmd, C.Unlock):
                sfx("door_open")
                self.world.unlock(cmd.room)
            elif isinstance(cmd, C.Wait):
                self.wait_t, self.block = cmd.seconds, "wait"
                return
            elif isinstance(cmd, C.Sfx):
                self.game.audio.play_sfx(cmd.name, cmd.vol, cmd.delay)
            elif isinstance(cmd, C.Shake):
                self.shake_amt, self.shake_t = cmd.amount, cmd.seconds
            elif isinstance(cmd, C.Flag):
                self.state.flags.add(cmd.name)
            elif isinstance(cmd, C.Remember):
                sty = self.state.story
                if cmd.kind == "fact":
                    sty.learn(cmd.key)
                elif cmd.kind == "clue":
                    if sty.clue(cmd.key):
                        self.fx.spawn("star", self.emma.x, self.emma.y - 34, 3)
                        self.game.audio.play_sfx("clue")
                elif cmd.kind == "count":
                    sty.count(cmd.key, cmd.value)
                elif cmd.kind == "note":
                    sty.note(cmd.key)
                elif cmd.kind == "choice":
                    sty.choose(cmd.key, cmd.value)
                elif cmd.kind == "signal":
                    sty.signal(cmd.key, cmd.value)
                elif cmd.kind == "memory":
                    sty.remember(cmd.key)
                    sfx("memory_box")
            elif isinstance(cmd, C.Journal):
                if not any(j["key"] == cmd.key for j in self.state.story.journal):
                    sfx("journal_write", delay=0.3)
                self.state.story.add_journal(cmd.key, cmd.text)
            elif isinstance(cmd, C.Fade):
                self.fade_to, self.fade_speed = cmd.to, 1.0 / max(0.01, cmd.seconds)
                self.block = "fade"
                return
            elif isinstance(cmd, C.CardText):
                self.card_text = (cmd.title, cmd.sub)
                if cmd.title:
                    sfx("card")
            elif isinstance(cmd, C.Place):
                c = self.chars[cmd.who]
                c.x, c.y, c.target, c.route, c.home = cmd.x, cmd.y, None, [], (cmd.x, cmd.y)
            elif isinstance(cmd, C.SetDay):
                self.state.story.day = cmd.day
                self.brain.reset_day()
            elif isinstance(cmd, C.TimeOfDay):
                old = self.world.time
                if cmd.name == "outage":
                    sfx("power_down")
                    dim_music(0.12)                      # la musique s'efface pendant la panne
                elif old == "outage":
                    sfx("power_up")
                    dim_music(1.0)
                elif cmd.name == "morning" and old != "morning":
                    sfx("birds", delay=1.3)              # pendant que la carte "Saturday morning" est affichee
                self.world.time = cmd.name
            elif isinstance(cmd, C.Save):
                save.save(self)

    # ------------------------------------------------------------ sons lies aux changements visibles
    def _furn_sound(self, fid, new):
        """Le son part au MEME instant que le changement a l'ecran (donc toujours au bon moment, sans rien noter dans les scenarios)."""
        w = self.world
        if fid == "couch" and new in ("window", "tv", "diagonal"):
            if w.get("couch").state == "pending":
                sfx("plastic_rustle")
                sfx("couch_drag", delay=0.3)
            else:
                sfx("couch_drag")
        elif fid == "temp":
            old, new_t = w.temp, int(new)
            if new_t != old:
                sfx("dial_up" if new_t > old else "dial_down")
                if new_t > old and new_t >= 20:
                    sfx("heater_on", delay=0.55)
        elif fid == "dishes":
            lv = ["clean", "few", "dirty", "mountain"]
            if lv.index(new) > lv.index(w.dishes):
                sfx("dishes_pile")
        elif fid == "boxes":
            if new.isdigit() and w.get("boxes").state.isdigit() and int(new) < int(w.get("boxes").state):
                sfx("box_shuffle")
        elif fid == "plant":
            if new == "broken" and w.get("plant").state != "broken":
                sfx("plant_crash")
            elif new == "mended":
                sfx("plant_repot")

    def _footsteps(self, dt):
        if self.fade > 0.5:
            return
        for who, c in self.chars.items():
            if not c.moving:
                self._step_t[who] = 0.0
                continue
            self._step_t[who] -= dt
            if self._step_t[who] <= 0:
                self._step_t[who] = 0.27 if who == "emma" else 0.30
                dist = math.hypot(c.x - self.emma.x, c.y - self.emma.y)
                vol = 1.0 if who == "emma" else max(0.15, 0.75 - dist / 420)     # Adam est plus discret quand il est loin
                sfx("tile" if c.x > DIVIDER_X else "step", vol)

    # ------------------------------------------------------------ mise a jour
    def _base_expr(self, who):
        return {"low": "sad", "high": "happy"}.get(self.state.mood_tier(who), "neutral")

    def update(self, dt):
        self.hud.update(dt)
        self.fx.update(dt)
        self.world.update(dt)
        self.dialogue.update(dt)
        free = self.gen is None
        step = self.fade_speed * dt
        self.fade += max(-step, min(step, self.fade_to - self.fade))
        if free and self.fade < 0.05:
            self.brain.update(dt, self)
            free = self.gen is None
        if free:
            self.emma.control(dt, pygame.key.get_pressed(), self.world)
            self.target = self._find_target()
        else:
            self.target = None
        for who, c in self.chars.items():
            c.update(dt, self.world, self._base_expr(who), wander=(who == "adam" and free and self.brain.wandering))
        self._footsteps(dt)
        if self.gen is not None:
            if self.block == "walk" and all(c.target is None for c in self.chars.values()):
                self._advance(None)
            elif self.block == "fade" and abs(self.fade - self.fade_to) < 0.01:
                self._advance(None)
            elif self.block == "wait":
                self.wait_t -= dt
                if self.wait_t <= 0:
                    self._advance(None)
        self.shake_t = max(0.0, self.shake_t - dt)

    # ------------------------------------------------------------ dessin
    def draw(self, surf):
        c = self.canvas
        c.fill(COL_BG)
        self.world.draw_back(c)
        items = [(f.rect.bottom, 0, f) for f in self.world.furn if f.dynamic] + \
                [(ch.y, 1, ch) for ch in self.chars.values()]
        items.sort(key=lambda it: (it[0], it[1]))
        for _, kind, o in items:
            if kind == 0:
                self.world.draw_item(c, o)
            else:
                o.draw(c)
        if self.target:
            self.world.draw_highlight(c, self.target)
        self.world.draw_front(c)
        self.fx.draw(c)
        if self.target and self.gen is None:
            self._draw_prompt(c)
        ox = oy = 0
        if self.shake_t > 0:
            ox = int(self.shake_amt * math.sin(self.shake_t * 70))
            oy = int(self.shake_amt * 0.5 * math.cos(self.shake_t * 55))
        surf.fill(COL_BG)
        surf.blit(c, (ox, oy))
        self.hud.draw(surf)
        self._draw_objective(surf)
        self.dialogue.draw(surf)
        if self.fade > 0.01:
            ov = pygame.Surface((W, H))
            ov.fill((16, 12, 20))
            ov.set_alpha(int(255 * min(1.0, self.fade)))
            surf.blit(ov, (0, 0))
            if self.card_text[0] and self.fade > 0.9:
                draw_text(surf, self.card_text[0], (W // 2, H // 2 - 14), 54, COL_TEXT, "center")
                draw_text(surf, self.card_text[1], (W // 2, H // 2 + 22), 26, COL_ACCENT, "center")

    def _draw_prompt(self, c):
        name = self.target.name
        hint = "Press E to talk" if self.target.id == "adam" else "Press E to interact"
        w = max(132, Fonts.get(18).size(name)[0] + 20, Fonts.get(16).size(hint)[0] + 20)
        h = 36
        x, y = int(self.emma.x), int(self.emma.y) + 8
        if y + h > H - 6:
            y = int(self.emma.y) - 58
        r = pygame.Rect(0, 0, w, h)
        r.midtop = (max(w // 2 + 4, min(W - w // 2 - 4, x)), y)
        pygame.draw.rect(c, COL_PANEL, r, border_radius=6)
        pygame.draw.rect(c, COL_ACCENT, r, 1, border_radius=6)
        draw_text(c, name, (r.centerx, r.y + 11), 18, COL_ACCENT, "center")
        draw_text(c, hint, (r.centerx, r.y + 26), 16, COL_TEXT, "center")
        
        
    def _draw_objective(self, surf):
        if self.gen is not None or self.fade > 0.05:
            return
        msg = flow.objective(self)
        if msg:
            img = pygame.font.Font(None, 17).render(msg, True, COL_TEXT)
            r = img.get_rect(topleft=(8, HUD_H + 5)).inflate(10, 6)
            bg = pygame.Surface(r.size, pygame.SRCALPHA)
            bg.fill((30, 22, 28, 170))
            surf.blit(bg, r)
            surf.blit(img, (r.x + 5, r.y + 3))
        draw_text(surf, "J: journal   Esc: pause", (W - 8, H - 6), 16, COL_TEXT, "bottomright")
