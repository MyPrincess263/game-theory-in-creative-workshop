"""Pour CHAQUE objet : existe-t-il une position marchable ou la touche E le cible vraiment ?"""
import os, sys
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame, tempfile, save
save.PATH = type(save.PATH)(tempfile.mkdtemp()) / "r.json"
from game import Game
from scenes.apartment import ApartmentScene
g = Game(); sc = ApartmentScene(g); g.stack = [sc]
sc.state.unlocked.add("kitchen")
bad = []
for f in sc.world.furn:
    if f.id == "door" or not sc.world.interactive(f):
        continue
    ok = False
    for x in range(10, 630, 4):
        for y in range(128, 354, 4):
            sc.emma.x, sc.emma.y = x, y
            if sc.emma.feet().collidelist(sc.world.solids()) != -1:
                continue
            sc.adam.x, sc.adam.y = 5, 5
            t = sc._find_target()
            if t is not None and t.id == f.id:
                ok = True; break
        if ok: break
    print(f"{f.id:12s}", "OK" if ok else "UNREACHABLE")
    if not ok: bad.append(f.id)
assert not bad, bad
