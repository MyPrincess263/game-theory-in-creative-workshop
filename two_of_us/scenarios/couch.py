"""Scenario 1 : Ou va le canape ?  -> JEU DE COORDINATION (type 'bataille des sexes').
Gains (Emma, Adam) : fenetre/fenetre = (4,3) ; TV/TV = (3,4) ; desaccord = (0,0).
Deux equilibres de Nash (se retrouver), chacun prefere un equilibre different."""
from game_theory import Game2x2
from scenarios.commands import *

COUCH_GAME = Game2x2(("window", "tv"), ("window", "tv"), {
    ("window", "window"): (4, 3), ("tv", "tv"): (3, 4),
    ("window", "tv"): (0, 0), ("tv", "window"): (0, 0),
})
assert set(COUCH_GAME.pure_nash()) == {("window", "window"), ("tv", "tv")}
assert COUCH_GAME.dominant_action(0) is None          # aucune action dominante : il faut se COORDONNER

LABEL = {"window": "the window", "tv": "the TV"}


def adam_pick(ctx, asked, last_emma):
    st = ctx.state
    if last_emma is not None:                 # 2e essai : Adam s'adapte a ce qu'Emma a joue
        return last_emma if ctx.rng.random() < 0.7 else "tv"
    p_tv = 0.8 if asked else 0.6              # s'il a dit "TV", il s'y tient plus souvent
    if st.stats["adam"]["mood"] < 40:
        p_tv = max(p_tv, 0.75)                # Adam de mauvaise humeur = plus tetu
    return "tv" if ctx.rng.random() < p_tv else "window"


def run(ctx):
    st = ctx.state
    yield Walk("emma", 126, 226, False)
    yield Walk("adam", 264, 226, True)
    yield Face("emma", "right")
    yield Face("adam", "left")
    yield Say("narrator", "Warning: the following scene contains furniture. Viewer discretion is advised.", "neutral")
    yield Say("emma", "The couch! Our first real furniture purchase!", "happy")
    yield Say("adam", "It's beautiful. It's comfortable. It's going to ruin our relationship.", "neutral")
    yield Say("emma", "Excuse me?", "surprised")
    yield Say("adam", "Where does it face? This is a BIG decision.", "surprised")
    yield Say("emma", "Obviously the window. Natural light, beautiful mornings!", "happy" )
    yield Say("adam", "The TV, Emma. I didn't buy a couch to watch the wall.", "surprised")
    asked, last_emma, rounds = False, None, 0
    while True:
        rounds += 1
        options = ["Face the window", "Face the TV"]
        if not asked and rounds == 1:
            options.append("Ask Adam what he thinks first")
        intro = ("You both grab the couch. Where does it face?" if rounds == 1
                 else "Round two. Same couch, same people. Say nothing and push on three.")
        i = yield Choose(options, intro)
        if i == 2:
            asked = True
            rounds -= 1
            yield Say("emma", "Wait. Before we lift anything: what do YOU want?", "neutral")
            yield Say("adam", "Honestly? TV. But I'm flexible. Tell me where to push and I'll push.", "happy")
            continue
        emma_pick = ("window", "tv")[i]
        adam_p = adam_pick(ctx, asked, last_emma)
        yield Say("narrator", f"On three, Emma pushed toward {LABEL[emma_pick]}. Adam pushed toward {LABEL[adam_p]}.", "neutral")
        pe, pa = COUCH_GAME.payoff(emma_pick, adam_p)
        st.history.append({"scenario": "couch", "round": rounds, "emma": emma_pick, "adam": adam_p})

        if emma_pick == adam_p:                                       # ---- coordination reussie
            yield Furn("couch", emma_pick)        # plastique + raclement : joues par le moteur au meme instant
            yield Wait(1.0)
            yield Sfx("good")
            yield Stat("emma", "mood", (pe - 2) * 4)
            yield Stat("adam", "mood", (pa - 2) * 4)
            yield Stat("both", "love", 3)
            yield Stat("both", "trust", 4)
            yield Fx("heart", "both", 3)
            if emma_pick == "tv":
                yield Emote("emma", "blush", 4)
                yield Emote("adam", "happy", 4)
                yield Say("narrator", "You both agreed! The couch is facing the TV, and somehow nobody has filed a furniture-related complaint.", "neutral")
                yield Say("emma", "Fine. Movie nights it is. But the window gets a plant.", "blush")
                yield Say("adam", "Deal. And a snack table. Non-negotiable.", "happy")
            else:
                yield Emote("emma", "happy", 4)
                yield Emote("adam", "blush", 4)
                yield Say("narrator", "Sunlight wins! The couch faces the window, and Adam is already calculating the exact angle of the TV's reflection.", "neutral")
                yield Say("emma", "Look at that light! Our living room is gorgeous.", "happy")
                yield Say("adam", "Beautiful. If I squint, I can almost see the TV in the glass.", "blush")
            if COUCH_GAME.is_nash(emma_pick, adam_p):
                yield Say("narrator", "Nobody wants to move it ever again. Economists call that stable. You call it Tuesday.", "neutral")
            st.outcomes["couch"] = {"final": emma_pick, "rounds": rounds, "payoff": (pe, pa)}
            break

        # ---- desaccord
        yield Sfx("couch_stuck")
        yield Shake(4, 0.5)
        yield Fx("dust", "both", 3)
        yield Fx("question", "both", 1)
        yield Sfx("bad", 0.5)
        yield Stat("both", "mood", -4)
        if rounds >= 2:                                               # ---- compromis force
            yield Furn("couch", "diagonal")
            yield Wait(0.8)
            yield Stat("both", "trust", -1)
            yield Emote("emma", "sad", 4)
            yield Emote("adam", "sad", 4)
            yield Say("narrator", "Two stubborn people, one couch. It now faces a corner of the room. It is, somehow, still comfortable.", "neutral")
            yield Say("emma", "It's... modern. Very modern. Extremely intentional.", "sad")
            yield Say("adam", "We should charge people to look at it.", "neutral")
            yield Say("emma", "We should charge people to move it.", "happy")
            st.outcomes["couch"] = {"final": "diagonal", "rounds": rounds, "payoff": (1, 1)}
            break
        last_emma = emma_pick

        yield Say("narrator", "The couch has not moved an inch. It is already the most mature member of this household.", "neutral")
        yield Say("emma", "Adam. We're losing a fight against a sofa.", "surprised")
        yield Say("adam", "I'm not losing. I'm negotiating with furniture.", "neutral")
        yield Say("adam", "One more try. On three. And no betrayal this time.", "neutral")


        yield Say("adam", "Okay. Let's pick at the same time, for real this time.", "neutral")

    final = st.outcomes["couch"]["final"]
    label = {"window": "The couch faces the window. Sunshine wins.", "tv": "The couch faces the TV. Movie nights are officially a thing.",
             "diagonal": "The couch faces a corner. We call it 'modern'."}[final]
    yield Journal("fri_couch", label)
    yield Flag("couch_done")
    yield Unlock("kitchen")                 # son de porte joue par le moteur
    yield Wait(1.4)
    yield Say("adam", "Okay, the kitchen door is open. A kitchen! Real, working, slightly empty.", "happy")
    yield Say("adam", "Now we can sit down properly. I bought popcorn, by the way.", "happy")
