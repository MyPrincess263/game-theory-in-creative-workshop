"""Journal partage (touche J) : resumes courts des moments importants, indices et souvenirs decouverts.
N'affiche JAMAIS un indice non decouvert."""
import pygame
from settings import *
from scenes.base import Scene
from sprites import draw_text, wrap_text, Fonts
from story import DAY_NAMES, CLUE_TEXT, FACT_TEXT, MEMORY_TEXT

PAGES = ("Friday", "Saturday", "Sunday", "Clues & notes")


class JournalScene(Scene):
    overlay = True

    def __init__(self, game, state):
        super().__init__(game)
        self.state = state
        self.page = min(state.story.day, 2)
        from audio import sfx
        sfx("page_turn")

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            from audio import sfx
            if e.key in (pygame.K_ESCAPE, pygame.K_j, pygame.K_RETURN):
                sfx("back")
                self.game.pop()
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self.page = (self.page + 1) % len(PAGES)
                sfx("page_turn")
            elif e.key in (pygame.K_LEFT, pygame.K_a, pygame.K_q):
                self.page = (self.page - 1) % len(PAGES)
                sfx("page_turn")

    def _lines(self):
        s = self.state.story
        if self.page < 3:
            items = [j["text"] for j in s.journal if j["day"] == self.page]
            return items or ["(Nothing written yet.)"]
        out = []
        if s.facts:
            out.append("What I know about Adam:")
            out += ["- " + FACT_TEXT[f] for f in s.facts if f in FACT_TEXT]
        if s.clues:
            out.append("Things that seem odd:")
            out += ["- " + CLUE_TEXT[c] for c in s.clues if c in CLUE_TEXT]
        if s.memories:
            out.append("Memories:")
            out += ["- " + MEMORY_TEXT[m] for m in s.memories if m in MEMORY_TEXT]
        return out or ["(Nothing noted yet. Look around the apartment.)"]

    def draw(self, surf):
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((20, 14, 22, 200))
        surf.blit(dim, (0, 0))
        r = pygame.Rect(40, 24, W - 80, H - 48)
        pygame.draw.rect(surf, (242, 228, 200), r, border_radius=8)
        pygame.draw.rect(surf, (130, 96, 70), r, 3, border_radius=8)
        draw_text(surf, "Our Apartment Journal", (r.centerx, r.y + 18), 30, (110, 70, 50), "center", False)
        tabs = r.x + 20
        for i, name in enumerate(PAGES):
            col = (170, 60, 70) if i == self.page else (150, 130, 110)
            tabs += draw_text(surf, name, (tabs, r.y + 38), 21, col, "topleft", False).w + 18
        y = r.y + 66
        size = 21
        while size > 12:
            font = Fonts.get(size)
            lh = size - 5
            if sum(len(wrap_text(it, font, r.w - 44)) * lh + 6 for it in self._lines()) <= r.bottom - 26 - y:
                break
            size -= 1
        font, lh = Fonts.get(size), size - 5
        for item in self._lines():
            for line in wrap_text(item, font, r.w - 44):
                draw_text(surf, line, (r.x + 22, y), size, (70, 50, 46), "topleft", False)
                y += lh
            y += 6
        draw_text(surf, "<  >  change page      J / Esc  close", (r.centerx, r.bottom - 14), 17, (130, 100, 90), "center", False, max_w=r.w - 30)
