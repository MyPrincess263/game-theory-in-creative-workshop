"""Vendredi 1 : Le thermostat -> DOMINANCE, MEILLEURE REPONSE, EQUILIBRE DE NASH.
Emma : garder 18 / couper la poire en deux (20).  Adam : monter le chauffage / mettre un pull.
Gains (Emma, Adam) :
  (garder, monter)=(1,3) (garder, pull)=(4,2) (milieu, monter)=(2,4) (milieu, pull)=(3,3)
'Monter' est dominante pour Adam ; la meilleure reponse d'Emma a 'monter' est 'milieu' -> unique Nash (milieu, monter)."""
from game_theory import Game2x2
from scenarios.dsl import *

THERMO_GAME = Game2x2(("keep", "halfway"), ("up", "sweater"), {
    ("keep", "up"): (1, 3), ("keep", "sweater"): (4, 2),
    ("halfway", "up"): (2, 4), ("halfway", "sweater"): (3, 3),
})
assert THERMO_GAME.dominant_action(1) == "up" and THERMO_GAME.dominant_action(0) is None
assert THERMO_GAME.best_responses(0, "up") == ["halfway"] and THERMO_GAME.best_responses(0, "sweater") == ["keep"]
assert THERMO_GAME.pure_nash() == [("halfway", "up")]

TEMP = {("keep", "up"): 21, ("keep", "sweater"): 18, ("halfway", "up"): 22, ("halfway", "sweater"): 20}
JOURNAL = {
    ("keep", "up"): "We fought over the dial and ended at 21. Nobody is happy, nobody is frozen.",
    ("keep", "sweater"): "I won the thermostat war. Adam is wearing two sweaters and a look of betrayal.",
    ("halfway", "up"): "I met Adam halfway at 20. He kept walking to 22. Smug, but warm.",
    ("halfway", "sweater"): "20 degrees and a blanket. A rare, perfect truce.",
}


def adam_pick(ctx):
    """Adam joue (presque toujours) sa strategie dominante. Il n'utilise que son humeur : aucune memoire narrative."""
    mood = ctx.state.stats["adam"]["mood"]
    return "up" if ctx.rng.random() < (0.9 if mood <= 70 else 0.7) else "sweater"


def run(ctx):
    st = ctx.state
    yield Walk("emma", 318, 138, False)
    yield Walk("adam", 296, 140, True)
    yield Face("emma", "up")
    yield Face("adam", "right")
    yield Emote("adam", "sad", 5)
    yield A("Emma. We need to talk.", "sad")
    yield E("Oh no. What did I do?", "surprised")
    yield A("The thermostat. It's attacking me.", "sad")
    yield E("It's a machine, Adam.", "neutral")
    yield A("A machine with a personal grudge.", "sad")
    i = yield reply(
        "It's actually perfect. Stop complaining.",
        "It's 18 degrees. That's... normal?",
        "Put a sweater on. I'm not your heating system."
    )
    st.story.choose("thermo_line", i)
    if i == 0:
        yield A("Perfect?! My toes have officially resigned.", "surprised")
        yield E("I'll send them a farewell card.", "happy")
    elif i == 1:
        yield A("18 degrees?! That's refrigerator territory!", "sad")
        yield E("Great. We can save money on groceries.", "happy")
    else:
        yield A("I'm already wearing a sweater! It's fighting for its life.", "sad")
        yield E("Tell it to stay strong.", "happy")
    yield A("Fine. The dial decides. On three. And NO cheating.", "neutral")

    c = yield Choose(["Guard the dial at 18", "Meet halfway: 20"], "You both reach for the dial...")
    e_act = ("keep", "halfway")[c]
    a_act = adam_pick(ctx)
    st.history.append({"scenario": "thermostat", "emma": e_act, "adam": a_act})
    pe, pa = THERMO_GAME.payoff(e_act, a_act)
    temp = TEMP[(e_act, a_act)]
    if temp == ctx.world.temp:
        yield Sfx("tick")           # le cadran ne bouge pas : un simple clic (sinon dial_up / dial_down jouent tout seuls)
    yield Furn("temp", str(temp))
    yield Wait(0.6)
    for who, p in (("emma", pe), ("adam", pa)):
        yield Stat(who, "mood", (p - 2.5) * 4)
    if (e_act, a_act) == ("keep", "up"):
        yield Shake(3, 0.4)
        yield Emote("emma", "angry", 5)
        yield E(f"{temp}?! That's not a temperature, that's a surrender.", "angry")
        yield A("You pulled it down twice. I counted.", "surprised")
    elif (e_act, a_act) == ("keep", "sweater"):
        yield Emote("adam", "blush", 5)
        yield Emote("emma", "happy", 5)
        yield A("Fine. 18. I'm putting on the Sweater of Shame.", "blush")
        yield E("Look at you. Cozy and defeated.", "happy")
        yield Flag("deco_blanket")
    elif (e_act, a_act) == ("halfway", "up"):
        yield Emote("adam", "happy", 5)
        yield Emote("emma", "surprised", 5)
        yield E("I said 20! I met you halfway and you kept walking.", "surprised")
        yield A("I heard 'start at 20'. Then I went to 22.", "happy")
    else:
        yield Fx("heart", "both", 3)
        yield Sfx("good")
        yield Stat("both", "love", 3)
        yield Stat("both", "trust", 2)
        yield A("20 degrees and a blanket. Did we just... agree? Narrator, are you seeing this?", "happy")
        yield E("Write it down. This never happens again.", "blush")
        yield Flag("deco_blanket")
    st.outcomes["thermostat"] = {"emma": e_act, "adam": a_act, "payoff": (pe, pa), "temp": temp}
    yield Journal("fri_thermo", JOURNAL[(e_act, a_act)])
    yield N("Fun fact: you just did game theory. Nobody tell the player. They think this is a comedy.")
    yield Flag("thermostat_done")
    yield A("Okay. Next problem: the couch is still in its plastic. Where does it even go?", "neutral")
    yield Wait(0.3)
