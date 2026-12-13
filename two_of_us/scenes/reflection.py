"""Ecran de reflexion final : c'est ICI que les notions de theorie des jeux sont nommees, a partir de ce que le joueur a vecu."""
import pygame
from settings import *
from scenes.base import Scene
from sprites import draw_text, wrap_text, Fonts


def _letters(rounds):
    return " ".join(("W" if e == "wash" else "x") + "/" + ("W" if a == "wash" else "x") for e, a in rounds)


def build_pages(st):
    o = st.outcomes
    P = []
    t = o.get("thermostat")
    if t:
        P.append(("The thermostat", "Dominance, best response, Nash equilibrium",
                  [f"Adam's 'turn it up' was a dominant strategy: better for him whatever you did. Your best response to it was to meet him halfway.",
                   f"You chose '{'guard 18' if t['emma'] == 'keep' else 'meet halfway'}' and Adam chose '{'turn it up' if t['adam'] == 'up' else 'sweater'}': the dial ended at {t['temp']} degrees.",
                   "The unique Nash equilibrium was halfway + turn up: neither of you could do better by changing alone."]))
    c, m = o.get("couch"), o.get("movie")
    if c or m:
        lines = ["Coordination games have several equilibria: 'we both agree' works whichever way you agree, but you each prefer a different one.",
                 "Talking first (asking Adam) changes the odds: it's a way of coordinating without changing the payoffs."]
        if c:
            lines.insert(0, f"Couch: you ended with '{c['final']}' after {c['rounds']} round(s).")
        if m:
            lines.insert(1, f"Movie or board game: '{m['final']}' after {m['rounds']} round(s).")
        P.append(("The couch and the sofa", "Coordination games, multiple Nash equilibria", lines))
    r = o.get("remote")
    if r:
        hits = sum(1 for a, b in zip(r["emma_picks"], r["adam_guesses"]) if a == b)
        n = len(r["emma_picks"])
        P.append(("The remote control", "Zero-sum games, mixed strategies, randomization",
                  [f"Adam found the remote {hits} time(s) out of {n}. He only used what he had seen you do.",
                   "With no pure equilibrium, the unexploitable play is 50/50. A pattern is information you give away." +
                   (f" You let a coin decide {r['coins']} time(s)." if r["coins"] else " You never used the coin."),
                   f"Winner: {'you' if r['winner'] == 'emma' else 'Adam'}."]))
    d = o.get("dishes")
    if d:
        P.append(("The chores", "Prisoner's dilemma, repeated games, Tit-for-Tat",
                  [f"Rounds (you/Adam, W = washed, x = avoided): {_letters(d['rounds'])}",
                   "Avoiding is always tempting (dominant), yet washing together beats avoiding together.",
                   "After the first round Adam played Tit-for-Tat: he copied your last move. Repetition makes cooperation worth it."]))
    g = o.get("grocery")
    if g:
        P.append(("The grocery budget", "Borda count, strategic voting, collective choice",
                  [f"Points: " + ", ".join(f"{k} {v}" for k, v in g["points"].items()),
                   f"Baskets bought: {', '.join(g['winners'])}.",
                   "Your ballot was the best response to Adam's ranking." if g["was_best"] else
                   f"A different ballot would have got you more (your best possible score was {g['best_utility']}, you got {g['utility'][0]}). That's strategic voting."]))
    s = o.get("surprise")
    if s:
        names = {"home": "stay in", "restaurant": "go to the restaurant", "ask": "ask him"}
        P.append(("The surprise", "Incomplete information, Bayesian beliefs",
                  [f"Every clue updated your belief that Adam wanted a quiet night. By the end you gave it {int(s['belief'] * 100)}%.",
                   f"With that belief, the best option was to {names[s['best']]}. You chose to {names[s['proposal']]}.",
                   f"You gathered {s['clues']} clue(s) and {s['facts']} thing(s) about Adam. Information has value."]))
    f = o.get("finale")
    if f:
        P.append(("The weekend challenge", "Stag hunt and chicken",
                  [f"Sunday jar (stag hunt): you {f['stag'][0]}, Adam {f['stag'][1]}. Cooperating pays most, but only if trusted.",
                   f"The corner (chicken): you {f['chicken'][0]}, Adam {f['chicken'][1]}. If both hold, both lose.",
                   "Trust and reputation, built in the earlier days, changed how Adam played."]))
    P.append(("What this weekend was about", "Can two people with different preferences learn to make decisions together?",
              ["The point was never to beat Adam. Every decision affected someone else, and the best results came from understanding them.",
               "Every Sunday: one decision together."]))
    return P


class ReflectionScene(Scene):
    def __init__(self, game, state):
        super().__init__(game)
        self.pages = build_pages(state)
        self.i = 0

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN or (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1):
            k = getattr(e, "key", None)
            if k == pygame.K_ESCAPE or (self.i == len(self.pages) - 1 and k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e)):
                from scenes.title import TitleScene
                self.game.change_scene(TitleScene(self.game))
            elif k in (pygame.K_LEFT, pygame.K_a, pygame.K_q):
                self.i = max(0, self.i - 1)
                self.game.audio.play_sfx("page_turn")
            else:
                self.i = min(len(self.pages) - 1, self.i + 1)
                self.game.audio.play_sfx("page_turn")

    def draw(self, surf):
        surf.fill(COL_BG)
        title, concept, lines = self.pages[self.i]
        draw_text(surf, "Looking back", (W // 2, 24), 24, COL_ACCENT, "center")
        draw_text(surf, title, (W // 2, 56), 42, COL_TEXT, "center")
        draw_text(surf, concept, (W // 2, 90), 24, COL_ACCENT, "center")
        y = 124
        font = Fonts.get(23)
        for item in lines:
            for line in wrap_text(item, font, W - 90):
                draw_text(surf, line, (45, y), 23, COL_TEXT)
                y += 18
            y += 10
        last = self.i == len(self.pages) - 1
        draw_text(surf, f"{self.i + 1}/{len(self.pages)}   " + ("Enter: main menu" if last else "Enter / click: next   Left: back   Esc: main menu"),
                  (W // 2, H - 16), 18, COL_TEXT, "center", max_w=W - 20)
