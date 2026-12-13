"""Interface : barres de statut animees, boite de dialogue, menus."""
import pygame
from settings import *
from sprites import CHAR_INFO, Fonts, draw_text, wrap_text, draw_portrait, draw_icon
from state import CHARS, STATS

PANEL_W = 206
INK = (74, 48, 32)          # texte fonce sur parchemin


def nine_slice(src, border, size):
    """Etire une petite image 'src' a 'size' : coins 1:1, bords et centre repetes (pixel art net)."""
    w, h = size
    sw, sh = src.get_size()
    b = border
    out = pygame.Surface((w, h), pygame.SRCALPHA)

    def tile(area, dest):
        piece = src.subsurface(area)
        pw, ph = piece.get_size()
        prev = out.get_clip()
        out.set_clip(dest)
        for yy in range(dest.y, dest.bottom, ph):
            for xx in range(dest.x, dest.right, pw):
                out.blit(piece, (xx, yy))
        out.set_clip(prev)

    tile((0, 0, b, b), pygame.Rect(0, 0, b, b))
    tile((sw - b, 0, b, b), pygame.Rect(w - b, 0, b, b))
    tile((0, sh - b, b, b), pygame.Rect(0, h - b, b, b))
    tile((sw - b, sh - b, b, b), pygame.Rect(w - b, h - b, b, b))
    tile((b, 0, sw - 2 * b, b), pygame.Rect(b, 0, w - 2 * b, b))
    tile((b, sh - b, sw - 2 * b, b), pygame.Rect(b, h - b, w - 2 * b, b))
    tile((0, b, b, sh - 2 * b), pygame.Rect(0, b, b, h - 2 * b))
    tile((sw - b, b, b, sh - 2 * b), pygame.Rect(w - b, b, b, h - 2 * b))
    tile((b, b, sw - 2 * b, sh - 2 * b), pygame.Rect(b, b, w - 2 * b, h - 2 * b))
    return out


_ui_cache = {}


def ui_panel(key, border, size):
    """Image d'UI etiree (cache). None si le fichier assets/images/ui/<key>.png n'existe pas."""
    from asset_loader import assets
    k = (key, size)
    if k not in _ui_cache:
        src = assets.image(f"ui/{key}.png")
        _ui_cache[k] = nine_slice(src, border, size) if src else None
    return _ui_cache[k]
STAT_COL = {"love": COL_LOVE, "trust": COL_TRUST, "mood": COL_MOOD}


class HUD:
    def __init__(self, state):
        self.state = state
        self.disp = {c: dict(state.stats[c]) for c in CHARS}
        self.flash = {(c, s): 0.0 for c in CHARS for s in STATS}
        self.pops = []

    def update(self, dt):
        up = down = False
        for who, stat, d in self.state.pop_events():
            self.flash[(who, stat)] = 0.7
            self.pops.append([who, stat, d, 1.4])
            if stat in ("love", "trust") and abs(d) >= 2:      # l'humeur bouge trop souvent pour faire du bruit
                up, down = up or d > 0, down or d < 0
        if up or down:
            from audio import stat_feedback
            stat_feedback(up, down)
        for c in CHARS:
            for s in STATS:
                cur, tgt = self.disp[c][s], self.state.stats[c][s]
                self.disp[c][s] = cur + (tgt - cur) * min(1.0, dt * 5)
                self.flash[(c, s)] = max(0.0, self.flash[(c, s)] - dt)
        for p in self.pops:
            p[3] -= dt
        self.pops = [p for p in self.pops if p[3] > 0]

    def draw(self, surf):
        pygame.draw.rect(surf, COL_PANEL, (0, 0, W, HUD_H))
        pygame.draw.line(surf, COL_PANEL_LIGHT, (0, HUD_H - 1), (W, HUD_H - 1))
        self._panel(surf, "emma", 4, True)
        self._panel(surf, "adam", W - 4 - PANEL_W, False)
        from scenarios import flow
        day = self.state.story.day
        for i, name in enumerate(("FRI", "SAT", "SUN")):
            r = pygame.Rect(W // 2 - 78 + i * 53, 6, 49, 17)
            on = i == day
            pygame.draw.rect(surf, COL_ACCENT if on else (70, 54, 66), r, border_radius=5)
            draw_text(surf, name, r.center, 17, COL_INK if on else (170, 150, 165), "center", False)
        done, total = flow.progress(self.state)
        draw_text(surf, flow.STAGE[day], (W // 2, 33), 17, COL_TEXT, "center")
        for k in range(total):
            x = W // 2 - (total - 1) * 7 + k * 14
            pygame.draw.circle(surf, COL_ACCENT if k < done else (70, 54, 66), (x, 45), 4)
            pygame.draw.circle(surf, COL_PANEL_LIGHT, (x, 45), 4, 1)

    def _panel(self, surf, who, x, left):
        info = CHAR_INFO[who]
        px = x if left else x + PANEL_W - 40
        cx = x + 46 if left else x
        pr = pygame.Rect(px, 4, 40, 44)
        expr = {"low": "sad", "high": "happy"}.get(self.state.mood_tier(who), "neutral")
        draw_portrait(surf, pr, who, expr)
        draw_text(surf, info["name"], (pr.centerx, pr.bottom - 7), 15, COL_TEXT, "center")
        for i, stat in enumerate(STATS):
            y = 7 + i * 14
            val = self.disp[who][stat]
            draw_icon(surf, stat, cx + 6, y + 4, 11, val)
            bar = pygame.Rect(cx + 16, y, 118, 9)
            pygame.draw.rect(surf, (30, 22, 28), bar, border_radius=3)
            fill = bar.copy()
            fill.w = int(bar.w * val / 100)
            if fill.w > 0:
                col = STAT_COL[stat]
                fl = self.flash[(who, stat)]
                if fl > 0:
                    k = min(1.0, fl / 0.7)
                    col = tuple(int(c + (255 - c) * k) for c in col)
                pygame.draw.rect(surf, col, fill, border_radius=3)
            pygame.draw.rect(surf, COL_PANEL_LIGHT, bar, 1, border_radius=3)
            draw_text(surf, str(int(round(val))), (bar.right + 5, y - 1), 16, COL_TEXT)
        for who2, stat, d, t in self.pops:
            if who2 != who:
                continue
            y = 7 + STATS.index(stat) * 14 - int((1.4 - t) * 8)
            col = COL_GOOD if d > 0 else COL_BAD
            img = Fonts.get(18).render(("+" if d > 0 else "") + str(int(round(d))), True, col)
            img.set_alpha(int(255 * min(1.0, t)))
            surf.blit(img, (cx + 16 + 118 - 28, y - 4))


def auto_voice_key(speaker, text):
    """Nom de fichier voix automatique : <personnage>/<debut_du_texte>_<hash>  (extension .mp3/.ogg/.wav)
    -> assets/audio/adam/why_is_it_so_cold_in_here_289e22.mp3. Le hash vient du texte : si la replique change, le nom change
    (la liste a jour est dans assets_checklist/voice_lines.csv, regeneree par tools/export_checklist.py)."""
    import re, zlib
    slug = "_".join(re.findall(r"[a-z0-9]+", text.lower()))[:44].strip("_") or "line"
    return f"{speaker}/{slug}_{zlib.crc32(text.encode('utf-8')) & 0xffffff:06x}"


LINE_LOG = None      # si c'est une liste, chaque replique affichee y est ajoutee (utilise par tools/export_checklist.py)


class DialogueBox:
    CPS = 55
    LINE_H = 15

    def __init__(self, audio):
        self.audio = audio
        self.active = False
        self.speaker, self.text, self.lines, self.expr = "narrator", "", [], "neutral"
        self.shown = 0.0
        self.cps = self.CPS
        self.options, self.sel, self.opt_delay, self.opt_rects = None, 0, 0.0, []
        self.t = 0.0
        self.appear, self.shown_any = 1.0, False

    @property
    def typing(self):
        return self.shown < len(self.text)

    def say(self, speaker, text, expr="neutral", voice=None, options=None):
        self.active = True
        self.speaker, self.text, self.expr = speaker, text, expr
        self.lines = wrap_text(text, Fonts.get(20), 500)
        self.shown = 0.0
        self.cps = self.CPS
        self.options, self.sel, self.opt_delay = options, 0, 0.0
        if not self.shown_any:
            self.appear = 0.0
        self.shown_any = True
        if not any(ch.isalpha() for ch in text):           # "..." : rien a doubler
            self.audio.stop_voice()
            return
        voice = voice or auto_voice_key(speaker, text)
        if LINE_LOG is not None:
            LINE_LOG.append((speaker, text, voice, expr, "prompt" if options else "say"))
        length = self.audio.play_voice(voice)   # remplace la voix precedente ; muet (0.0) si le fichier n'existe pas
        if length > 0:                           # le texte se tape au rythme de la voix et finit un peu avant elle
            self.cps = max(8.0, min(250.0, len(text) / max(0.3, length)))

    def update(self, dt):
        self.t += dt
        if not self.active:
            self.shown_any = False
            return
        self.appear = min(1.0, self.appear + dt * 7)
        if self.typing:
            before = int(self.shown)
            self.shown = min(len(self.text), self.shown + dt * self.cps)
            if int(self.shown) // 3 != before // 3 and not self.audio.voice_busy():   # pas de "blip" par-dessus une voix
                self.audio.play_sfx("blip_" + self.speaker)
            if not self.typing and self.options:
                self.opt_delay = 0.35      # evite de valider un choix par accident
        elif self.opt_delay > 0:
            self.opt_delay -= dt

    def handle_event(self, e):
        if not self.active:
            return None
        confirm = (e.type == pygame.KEYDOWN and e.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)) \
            or (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1)
        if self.typing:
            if confirm:
                self.shown = len(self.text)        # saute seulement la machine a ecrire
                if self.options:
                    self.opt_delay = 0.35
            return None
        if self.options:
            if self.opt_delay > 0:
                return None
            n = len(self.options)
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
                    self.sel = (self.sel - 1) % n
                    self.audio.play_sfx("tick")
                elif e.key in (pygame.K_DOWN, pygame.K_s):
                    self.sel = (self.sel + 1) % n
                    self.audio.play_sfx("tick")
                elif pygame.K_1 <= e.key <= pygame.K_9 and e.key - pygame.K_1 < n:
                    return ("choice", e.key - pygame.K_1)
                elif confirm:
                    return ("choice", self.sel)
            elif e.type == pygame.MOUSEMOTION:
                for i, r in enumerate(self.opt_rects):
                    if r.collidepoint(e.pos):
                        self.sel = i
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for i, r in enumerate(self.opt_rects):
                    if r.collidepoint(e.pos):
                        return ("choice", i)
            return None
        if confirm:
            self.audio.stop_voice()
            return "next"
        return None

    def draw(self, surf):
        if not self.active:
            return
        n = len(self.options) if self.options else 0
        h = max(76, 24 + len(self.lines) * self.LINE_H + (n * 19 + 6 if n else 16))
        rect = pygame.Rect(12, H - 8 - h + int((1 - self.appear) * 16), W - 24, h)
        info = CHAR_INFO[self.speaker]
        skin = ui_panel("panel", 6, rect.size)
        if skin:
            surf.blit(skin, rect)
        else:
            pygame.draw.rect(surf, COL_PANEL, rect, border_radius=8)
            pygame.draw.rect(surf, COL_PANEL_LIGHT, rect, 2, border_radius=8)
        draw_portrait(surf, pygame.Rect(rect.x + 10, rect.y + 12, 52, 52), self.speaker, self.expr)
        tag = Fonts.get(18).render(info["name"], False, COL_INK)
        tr = pygame.Rect(rect.x + 12, rect.y - 11, tag.get_width() + 16, 20)
        pygame.draw.rect(surf, info["shirt"], tr, border_radius=6)
        surf.blit(tag, (tr.x + 8, tr.y + 3))
        tx, y, remaining = rect.x + 74, rect.y + 16, int(self.shown)
        col = (255, 236, 190) if self.speaker == "narrator" else COL_TEXT
        if skin:
            col = INK
        for line in self.lines:
            part = line[:max(0, remaining)]
            remaining -= len(line) + 1
            if part:
                draw_text(surf, part, (tx, y), 20, col)
            y += self.LINE_H
        self.opt_rects = []
        if n and not self.typing:
            oy = rect.y + 14 + len(self.lines) * self.LINE_H + 6
            for i, opt in enumerate(self.options):
                r = pygame.Rect(tx - 4, oy + i * 19, rect.right - tx - 10, 18)
                self.opt_rects.append(r)
                slot = ui_panel("slot_sel" if i == self.sel else "slot_unsel", 4, r.size) if skin else None
                if slot:
                    surf.blit(slot, r)
                    if i == self.sel:
                        pygame.draw.polygon(surf, (206, 70, 70), [(r.x + 5, r.y + 4), (r.x + 5, r.y + 13), (r.x + 12, r.y + 9)])
                    draw_text(surf, f"{i + 1}. {opt}", (r.x + 16, r.y + 2), 20, INK)
                    continue
                if i == self.sel:
                    pygame.draw.rect(surf, COL_PANEL_LIGHT, r, border_radius=5)
                    pygame.draw.rect(surf, COL_ACCENT, r, 1, border_radius=5)
                    pygame.draw.polygon(surf, COL_ACCENT, [(r.x + 4, r.y + 4), (r.x + 4, r.y + 13), (r.x + 11, r.y + 9)])
                draw_text(surf, f"{i + 1}. {opt}", (r.x + 16, r.y + 2), 20, COL_ACCENT if i == self.sel else COL_TEXT)
        elif not n and not self.typing:
            b = int(pygame.math.Vector2(0, 1).rotate(self.t * 400).y * 2)
            x, y = rect.right - 20, rect.bottom - 16 + b
            pygame.draw.polygon(surf, COL_ACCENT, [(x - 5, y - 3), (x + 5, y - 3), (x, y + 4)])


class MenuItem:
    def __init__(self, label, on_select=None, on_adjust=None):
        self.label, self.on_select, self.on_adjust = label, on_select, on_adjust

    def text(self):
        return self.label() if callable(self.label) else self.label


class Menu:
    #def __init__(self, items, cx=W // 2, y=170, gap=30, size=30):
    def __init__(self, items, cx=W // 2, y=170, gap=30, size=30, col=COL_TEXT, sel_col=COL_ACCENT):
        self.items, self.cx, self.y, self.gap, self.size = items, cx, y, gap, size
        self.sel = 0
        self.col, self.sel_col = col, sel_col
        self.rects = []

    def _select(self, it):
        from audio import sfx
        sfx("back" if str(it.text()).split(" ")[0] in ("Back", "Resume") else "confirm")
        it.on_select()

    def handle_event(self, e):
        from audio import sfx
        it = self.items[self.sel]
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
                self.sel = (self.sel - 1) % len(self.items)
                sfx("tick")
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % len(self.items)
                sfx("tick")
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e, pygame.K_KP_ENTER) and it.on_select:
                self._select(it)
            elif e.key in (pygame.K_LEFT, pygame.K_a, pygame.K_q) and it.on_adjust:
                it.on_adjust(-1)
                sfx("tick")
            elif e.key in (pygame.K_RIGHT, pygame.K_d) and it.on_adjust:
                it.on_adjust(1)
                sfx("tick")
        elif e.type == pygame.MOUSEMOTION:
            for i, r in enumerate(self.rects):
                if r.collidepoint(e.pos) and self.sel != i:
                    self.sel = i
                    sfx("tick")
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.rects):
                if r.collidepoint(e.pos):
                    self.sel = i
                    if self.items[i].on_select:
                        self._select(self.items[i])
                    elif self.items[i].on_adjust:
                        self.items[i].on_adjust(1)
                        sfx("tick")

    def draw(self, surf):
        self.rects = []
        for i, it in enumerate(self.items):
            txt = it.text()
            if i == self.sel and it.on_adjust and not it.on_select:
                txt = "<  " + txt + "  >"
            r = draw_text(surf, txt, (self.cx, self.y + i * self.gap), self.size,
                          self.sel_col if i == self.sel else self.col, "center")
            self.rects.append(r.inflate(30, 6))