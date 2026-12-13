"""Verifications des mathematiques, de la separation narration/strategie, de la sauvegarde."""
import os, sys, re, random, tempfile
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from types import SimpleNamespace
import save
save.PATH = type(save.PATH)(tempfile.mkdtemp()) / "u.json"
from state import GameState
from game_theory import bayes_update
from scenarios import thermostat, movie, remote, dishes, grocery, surprise, finale, couch  # asserts a l'import

# 1. Les asserts de chaque scenario ont tourne a l'import (dominance, Nash, Pareto, somme nulle, mixte 50/50)
assert abs(bayes_update(0.5, [3.0]) - 0.75) < 1e-9
st = GameState()
assert abs(st.story.belief_quiet() - 0.5) < 1e-9
st.story.learn("crowds"); assert st.story.belief_quiet() > 0.5

# 2. Tit-for-Tat : tours 2-4 copient le dernier coup d'Emma, quel que soit le reste
ctx = SimpleNamespace(state=GameState(), rng=random.Random(1))
for last in ("wash", "avoid"):
    ctx.state.history = [{"scenario": "dishes", "round": 1, "emma": "wash", "adam": "avoid"}, {"scenario": "dishes", "round": 2, "emma": last, "adam": "wash"}]
    assert dishes.adam_choice(ctx, 2) == last
ctx.state.story.learn("budget"); ctx.state.story.clue("list")        # la memoire narrative ne change rien
assert dishes.adam_choice(ctx, 2) == last

# 3. Separation : les fonctions de strategie d'Adam ne lisent jamais 'story'
import inspect
for fn in (thermostat.adam_pick, movie.adam_pick, remote.adam_guess, dishes.adam_choice, dishes.adam_wash_probability,
           finale.adam_stag_probability, finale.adam_hold_probability):
    assert not re.search(r"\bstory\b", inspect.getsource(fn)), fn.__name__
print("strategy functions never read narrative memory: OK")

# 4. Borda + meilleure reponse
top, best = grocery.best_ballots()
assert top == 6 and all(grocery.utility(grocery.UTIL_EMMA, grocery.borda([b, grocery.ADAM_BALLOT])[1]) == 6 for b in best)

# 5. Bayes: EU et type
for p in (0.2, 0.9):
    eu = surprise.expected_utilities(p)
    print(f"p(quiet)={p}: best={max(eu, key=eu.get)}")

# 6. Sauvegarde / chargement / migration
from game import Game
from scenes.apartment import ApartmentScene
g = Game(); sc = ApartmentScene(g); g.stack = [sc]
sc.gen = None; sc.dialogue.active = False
sc.state.flags |= {"thermostat_done", "couch_done"}; sc.state.story.learn("quiet"); sc.state.story.add_journal("k", "t")
sc.world.set_state("plant", "droopy") if False else None
sc.world.get("plant").state = "broken"; sc.world.temp = 21
save.save(sc)
data = save.load(); assert data["version"] == save.SAVE_VERSION
sc2 = ApartmentScene(g, load=data)
assert "couch_done" in sc2.state.flags and sc2.state.story.knows("quiet") and sc2.world.get("plant").state == "broken" and sc2.world.temp == 21
old = {"state": {"flags": ["couch_done"]}}                      # ancienne sauvegarde minimale : jamais de crash ni de remise a zero
sc3 = ApartmentScene(g, load=save.migrate(old)); assert "couch_done" in sc3.state.flags
print("save/load/migrate: OK")
