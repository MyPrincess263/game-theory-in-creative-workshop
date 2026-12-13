"""Test automatique (sans fenetre) : un 'joueur robot' traverse tout le week-end avec des choix aleatoires.
Usage : python tests/playthrough.py [nb_parties]"""
import os, sys, random, tempfile
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from types import SimpleNamespace
import save
save.PATH = type(save.PATH)(tempfile.mkdtemp()) / "t.json"
from game import Game
from scenes.apartment import ApartmentScene
from scenes.reflection import ReflectionScene
from scenarios import flow

GAME = None
EXPLORE = ["boxes", "photo", "calendar", "sideboard", "phone", "bookshelf", "plant", "fridge", "sideboard", "phone", "plant", "thermostat", "window"]


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def play(seed, explore=True, log=False):
    rng = random.Random(seed)
    global GAME
    g = GAME = GAME or Game()
    sc = ApartmentScene(g)
    g.stack = [sc]
    sc.rng = random.Random(seed)
    surf = pygame.Surface((640, 360))
    explored = set()
    frames, dlg = 0, 0
    visited_labels = []
    while frames < 60000:
        frames += 1
        top = g.stack[-1]
        if isinstance(top, ReflectionScene):
            for _ in top.pages:
                top.handle_event(key(pygame.K_RETURN))
                top.draw(surf)
            return sc, frames
        sc.update(0.05)
        if frames % 20 == 0:
            sc.draw(surf)
        if sc.gen is not None:
            d = sc.dialogue
            if d.active:
                dlg += 1
                if d.typing:
                    sc.handle_event(key(pygame.K_RETURN))
                elif d.options:
                    d.opt_delay = 0
                    labels = d.options
                    pick = None
                    for i, l in enumerate(labels):
                        if "Call it a night" in l:
                            pick = i
                    if pick is None:
                        pick = rng.randrange(len(labels))
                    visited_labels.append(labels[pick])
                    sc.handle_event(key(pygame.K_1 + pick))
                else:
                    sc.handle_event(key(pygame.K_RETURN))
            continue
        if sc.fade > 0.05 or sc.dialogue.active:
            continue
        st = sc.state
        # 1) scenario de progression disponible ?
        oid = next((o for o in ("thermostat", "couch", "sink", "fridge", "table") if flow.scenario_for(sc, o) and "not_yet" not in flow.scenario_for(sc, o).__name__), None)
        if oid and (st.story.day != 2 or oid == "table"):
            sc._interact(SimpleNamespace(id=oid, name=oid)); continue
        day = st.story.day
        if explore and (day, "x") not in explored:
            for o in EXPLORE:
                if sc.world.interactive(sc.world.get(o)):
                    sc.emma.x, sc.emma.y = 200, 300
                    sc._interact(SimpleNamespace(id=o, name=o))
                    # on laisse tourner : les dialogues sont geres par la boucle
                    break
            else:
                explored.add((day, "x")); continue
            EXPLORE.append(EXPLORE.pop(0))
            explored_count = sum(1 for e in explored if e[0] == day)
            sc.flav["_n"] = sc.flav.get("_n", 0) + 1
            if sc.flav["_n"] % len(EXPLORE) == 0:
                explored.add((day, "x"))
            continue
        # 2) parler a Adam
        sc._interact(SimpleNamespace(id="adam", name="Adam"))
    raise RuntimeError(f"seed {seed}: blocage (day={sc.state.story.day}, flags={sorted(sc.state.flags)})")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    for s in range(n):
        sc, fr = play(s, explore=(s % 3 != 0))
        st = sc.state
        print(f"seed {s:2d} OK  frames={fr:5d}  clues={len(st.story.clues)} facts={len(st.story.facts)} "
              f"belief={st.story.belief_quiet():.2f} journal={len(st.story.journal)} flags={len(st.flags)}")
