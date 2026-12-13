"""Samedi 1 : Les corvees -> DILEMME DU PRISONNIER REPETE (4 moments de la journee).
Gains (Emma, Adam) : laver/laver = (3,3) ; laver/eviter = (0,5) ; eviter/laver = (5,0) ; eviter/eviter = (1,1).
Tentation T=5 > Recompense R=3 > Punition P=1 > Pigeon S=0  et  2R > T+S.
Adam : tour 1 = probabilite fondee sur confiance/humeur (modele existant) ; tours 2-4 = OEIL POUR OEIL (Tit-for-Tat)
sur l'historique des actions d'Emma (information qu'il a legitimement observee)."""
from game_theory import Game2x2
from scenarios.dsl import *

DISHES_GAME = Game2x2(("wash", "avoid"), ("wash", "avoid"), {
    ("wash", "wash"): (3, 3), ("wash", "avoid"): (0, 5),
    ("avoid", "wash"): (5, 0), ("avoid", "avoid"): (1, 1),
})
assert DISHES_GAME.dominant_action(0) == "avoid" and DISHES_GAME.dominant_action(1) == "avoid"
assert DISHES_GAME.pure_nash() == [("avoid", "avoid")]
assert DISHES_GAME.pareto_optimal("wash", "wash") and not DISHES_GAME.pareto_optimal("avoid", "avoid")

# effets sur UN personnage selon (mon action, action du partenaire) : (humeur, confiance, amour)
EFFECTS = {
    ("wash", "wash"): (8, 6, 4),
    ("wash", "avoid"): (-14, -10, -3),
    ("avoid", "wash"): (5, 3, -1),
    ("avoid", "avoid"): (-6, -3, 0),
}
SINK = {"emma": (482, 134), "adam": (510, 134)}
AWAY = {"emma": (450, 270), "adam": (420, 285)}
LEVELS = ["clean", "few", "dirty", "mountain"]
MOMENTS = [("Saturday, 9 am", "Breakfast"), ("Saturday, 1 pm", "Lunch"), ("Saturday, 5 pm", "Snack time"), ("Saturday, 9 pm", "Dinner")]


def adam_wash_probability(st):
    a = st.stats["adam"]
    return max(0.15, min(0.85, 0.5 + (a["trust"] - 50) / 150 + (a["mood"] - 50) / 250))


def adam_choice(ctx, rnd):
    st = ctx.state
    prev = [h for h in st.history if h["scenario"] == "dishes"]
    if not prev:                                       # tour 1 : modele probabiliste existant
        return "wash" if ctx.rng.random() < adam_wash_probability(st) else "avoid"
    return prev[-1]["emma"]                            # Tit-for-Tat : il copie le dernier coup d'Emma


def run(ctx):
    st, story = ctx.state, ctx.state.story
    level = 1
    yield Furn("dishes", LEVELS[level])
    yield Walk("emma", *SINK["emma"], False)
    yield Walk("adam", *SINK["adam"], True)
    yield Face("emma", "up")
    yield Face("adam", "up")
    yield A("Okay... the kitchen is becoming a situation.", "surprised")
    yield E("It's just a few plates.", "neutral")
    yield A("A FEW PLATES?! There's a civilization forming in that sink.", "surprised")
    yield E("Then congratulations. You're a father.", "happy")
    yield A("I'll take care of the dishes tomorrow.", "blush")
    i = yield reply(
        "You're right, I'll help.",
        "I thought you were doing it.",
        "Let's do it together tomorrow."
    )
    story.choose("chores_talk", i)
    yield [
        A("Really? I love you. And I love teamwork.", "happy"),
        A("Me? I thought YOU had it! I've been emotionally supporting the plates.", "surprised"),
        A("Together. Tomorrow. I'll even wear my special dishwashing outfit.", "happy")
    ][i]
    rounds = []
    for r in range(4):
        title, sub = MOMENTS[r]
        if r > 0:
            level = min(3, level + 1) if rounds[-1] == ("avoid", "avoid") else min(2, level + 1) if level < 2 else level
            yield from day_card(title, sub, Furn("dishes", LEVELS[level]), Place("emma", *SINK["emma"]), Place("adam", 420, 140), hold=1.6)
            yield Walk("adam", *SINK["adam"], True)
            yield Face("emma", "up")
            yield Face("adam", "up")
            if level == 3:
                yield Sfx("plates_wobble")
                yield A("I think that plate just moved. I'm calling a scientist.", "surprised")
            elif level == 2:
                yield A("The dishes are multiplying. I think they're having babies.", "neutral")
            prev_e, prev_a = rounds[-1]
            if prev_e == "avoid" and story.choice("chores_talk") == 2:
                yield A("Wait... didn't we say we'd do this together?", "surprised")
            elif prev_e == "avoid" and story.choice("chores_talk") == 0:
                yield A("You said you'd help. I'm just... remembering that.", "neutral")
            elif prev_e == "avoid" and story.n("chores_skipped") >= 2:
                yield A("I'm not keeping score. I'm just writing everything down for legal purposes.", "neutral")
            elif prev_e == "wash" and story.n("chores_helped") >= 2:
                yield A("You've really been pulling your weight. I noticed.", "happy")
        e_idx = yield Choose(["Wash the dishes", "Leave them for later"], f"{title}: {sub.lower()} dishes. What does Emma do?")
        e_act = ("wash", "avoid")[e_idx]
        a_act = adam_choice(ctx, r)
        rounds.append((e_act, a_act))
        st.history.append({"scenario": "dishes", "round": r + 1, "emma": e_act, "adam": a_act})
        story.count("chores_helped" if e_act == "wash" else "chores_skipped")
        if e_act == "avoid":
            yield Walk("emma", *AWAY["emma"], False)
            yield Fx("zzz", "emma", 2)
        if a_act == "avoid":
            yield Walk("adam", *AWAY["adam"], False)
            yield Fx("zzz", "adam", 2)
        yield Wait(0.1)
        yield Walk("emma", *(AWAY["emma"] if e_act == "avoid" else SINK["emma"]), True)
        if "wash" in (e_act, a_act):
            yield Sfx("dishes_wash")
            for who, act in (("emma", e_act), ("adam", a_act)):
                if act == "wash":
                    yield Fx("bubble", who, 4)
        yield Wait(1.2)
        for who, mine, other in (("emma", e_act, a_act), ("adam", a_act, e_act)):
            mood, trust, love = EFFECTS[(mine, other)]
            yield Stat(who, "mood", mood)
            yield Stat(who, "trust", trust)
            yield Stat(who, "love", love)
        if (e_act, a_act) == ("wash", "wash"):
            level = max(0, level - 2)
            yield Sfx("good")
            yield Fx("heart", "both", 3)
            yield Emote("emma", "happy", 4)
            yield Emote("adam", "happy", 4)
            yield A("Look at us! Two adults! Cleaning! Society is healing!", "happy")
        elif (e_act, a_act) == ("wash", "avoid"):
            level = max(0, level - 1)
            yield Sfx("bad")
            yield Fx("anger", "emma", 2)
            yield Emote("emma", "angry", 5)
            yield E("Sure. Go. I LOVE washing dishes. It's my passion. My destiny.", "angry")
            yield A("I was going to help! I just needed to... emotionally prepare.", "blush")
        elif (e_act, a_act) == ("avoid", "wash"):
            level = max(0, level - 1)
            yield Sfx("bad")
            yield Fx("sweat", "emma", 2)
            yield Emote("emma", "blush", 5)
            yield A("Interesting. Very interesting. I'm just... noting it.", "surprised")
            yield E("I was about to help! In a minute. Or two.", "blush")
        else:
            yield Sfx("dish_crash")
            yield Sfx("bad", 0.6)
            yield Fx("dust", "both", 3)
            yield N("You both chose peace. The sink chose violence.")
        yield Furn("dishes", LEVELS[level])
    helped = sum(1 for e, _ in rounds if e == "wash")
    pe = sum(DISHES_GAME.payoff(e, a)[0] for e, a in rounds)
    pa = sum(DISHES_GAME.payoff(e, a)[1] for e, a in rounds)
    st.outcomes["dishes"] = {"rounds": rounds, "emma": rounds[-1][0], "adam": rounds[-1][1], "payoff": (pe, pa), "helped": helped}
    yield Walk("emma", *SINK["emma"], False)
    yield Walk("adam", *SINK["adam"], True)
    if helped >= 3:
        yield A("You know what I like about this? We just... share it. It feels like home.", "happy")
        yield Journal("sat_chores", "Dishes took four rounds, but we got the hang of sharing. The kitchen sparkles.")
    elif helped >= 1:
        yield A("It wasn't perfect. But I'd like us to split these things, you know? Even when it's boring.", "neutral")
        yield Journal("sat_chores", "The kitchen is getting messy. I think we need to figure out how to share responsibilities.")
    else:
        yield A("Okay. Honestly? I'd really like us to share this stuff. It matters to me.", "sad")
        yield E("...Yeah. Fair.", "sad")
        yield Journal("sat_chores", "I skipped every round. Adam was patient, and the sink is a biohazard. We need a plan.")
    yield Remember("fact", "shared")
    yield Flag("dishes_done")
    yield Furn("boxes", "0")
    yield Say("adam", "Last box is gone, too. The apartment is starting to look like a real home.", "happy")
