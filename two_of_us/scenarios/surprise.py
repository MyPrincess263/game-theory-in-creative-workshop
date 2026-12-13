"""Dimanche 1 : La surprise -> INFORMATION INCOMPLETE, RAISONNEMENT BAYESIEN, CROYANCES.
Adam a un 'type' cache : veut-il une soiree CALME a la maison, ou SORTIR ? Emma ne le sait pas.
Chaque indice recueilli (conversations, objets) met a jour sa croyance par la regle de Bayes (story.belief_quiet).
Gains d'Emma selon (proposition, type d'Adam) ; le type reel d'Adam est 'calme' (c'est l'histoire).
Utilite esperee EU(action) = p*gain(calme) + (1-p)*gain(sortir)."""
from scenarios.dsl import *

ACTIONS = ("home", "restaurant", "ask")
PAYOFF_EMMA = {("home", "quiet"): 3.0, ("home", "social"): 2.0,
               ("restaurant", "quiet"): 2.0, ("restaurant", "social"): 4.0,
               ("ask", "quiet"): 2.8, ("ask", "social"): 2.8}
PAYOFF_ADAM = {("home", "quiet"): 4, ("restaurant", "quiet"): 1, ("ask", "quiet"): 3}
ADAM_TYPE = "quiet"
assert max(ACTIONS, key=lambda a: 0.9 * PAYOFF_EMMA[(a, "quiet")] + 0.1 * PAYOFF_EMMA[(a, "social")]) == "home"
assert max(ACTIONS, key=lambda a: 0.1 * PAYOFF_EMMA[(a, "quiet")] + 0.9 * PAYOFF_EMMA[(a, "social")]) == "restaurant"


def expected_utilities(p_quiet):
    return {a: p_quiet * PAYOFF_EMMA[(a, "quiet")] + (1 - p_quiet) * PAYOFF_EMMA[(a, "social")] for a in ACTIONS}


def gut_feeling(p):
    if p < 0.4:
        return "You think he might want a big night out."
    if p < 0.6:
        return "You honestly can't tell what he wants."
    if p < 0.8:
        return "You lean toward a quiet night in."
    return "You're pretty sure he wants a quiet night in."


CLUE_LINES = {
    "calendar": "Sunday, 7 pm. A star on the calendar.", "list": "Candles and 'the good pasta' on your list.",
    "drawer": "Those old ticket stubs in the drawer.", "phone": "That message: 'Did you finish the box yet?'",
    "letter": "Your letter. About this street.", "bag": "The little bag from the store.", "deflect": "You keep dodging my questions.",
}


def run(ctx):
    st, story = ctx.state, ctx.state.story
    yield Walk("emma", 300, 262, False)
    yield Walk("adam", 336, 262, True)
    yield Face("emma", "right")
    yield Face("adam", "left")
    yield Emote("adam", "surprised", 4)
    yield A("OH! Hello! Fancy seeing you here!", "surprised")
    yield E("We live together, Adam.", "neutral")
    yield A("Right. Yes. Very normal. Extremely normal.", "blush")
    yield E("Why are you standing in front of the table?", "neutral")
    yield A("I like tables. They're... horizontal.", "surprised")

    asked, rattled, guessed, steps = set(), 0, set(), 0
    while True:
        steps += 1
        p = story.belief_quiet()
        opts = ["Ask Adam a question", "Tell Adam what you noticed", "Make a guess", "Decide tonight's plan"]
        i = yield Choose(opts, f"({gut_feeling(p)})")
        if i == 0:
            qs = [("plan", "What are you planning for tonight?"), ("crowd", "Is it somewhere crowded?"), ("dress", "Do I need to dress up?")]
            qs = [q for q in qs if q[0] not in asked]
            if not qs:
                yield A("I've told you all I'm going to tell you.", "blush")
                continue
            j = yield Choose([q[1] for q in qs] + ["Never mind"], "Which question?")
            if j == len(qs):
                continue
            k = qs[j][0]
            asked.add(k)
            story.count("questions")
            if k == "plan":
                yield A("Plans? No plans. Just me, my mysterious behavior and absolutely no suspicious ingredients.", "blush")
                yield Remember("clue", "deflect")
            elif k == "crowd":
                yield A("Crowded? No. Absolutely not. Nobody else. Well... hardly anybody.", "surprised")
                yield Remember("signal", "q_crowd", 2.5)
            else:
                yield A("Wear something comfortable. Maybe... slightly nice comfortable.", "happy")
                yield Remember("signal", "q_dress", 1.2)
        elif i == 1:
            found = [c for c in story.clues if c in CLUE_LINES and c not in guessed][-3:]
            if not found:
                yield E("Hmm. I don't have anything concrete yet.", "neutral")
                yield A("Good. Keep it that way.", "happy")
                continue
            j = yield Choose([CLUE_LINES[c] for c in found] + ["Never mind"], "What do you bring up?")
            if j == len(found):
                continue
            guessed.add(found[j])
            rattled += 1
            yield E(CLUE_LINES[found[j]], "neutral")
            yield Emote("adam", "blush", 3)
            yield A(["Okay, that's... a coincidence.", "That's... that's also nothing.", "You've been snooping. I'm impressed. And scared."][min(rattled - 1, 2)], "blush")
            if rattled >= 3:
                yield A("Okay okay! Tonight. Seven. I'm making something. That's all you get.", "surprised")
                yield Remember("signal", "confession", 1.5)
        elif i == 2:
            g = yield Choose(["A big dinner at a restaurant", "A quiet night at home", "A gift", "No idea"], "What do you think it is?")
            if g == 0:
                yield A("Colder. Much colder. Crowds are not on the menu.", "surprised")
                yield Remember("signal", "g_rest", 1.3)
            elif g == 1:
                yield A("...Warmer.", "blush")
                yield Remember("signal", "g_home", 1.3)
            elif g == 2:
                yield A("Warm. Very warm. That's all.", "blush")
            else:
                yield A("Good. Keep it that way.", "happy")
        else:
            break
        if steps >= 9:
            yield A("Okay, Emma. Decide. The suspense is killing me.", "surprised")
            break
    p = story.belief_quiet()
    eu = expected_utilities(p)
    best = max(ACTIONS, key=lambda a: eu[a])
    c = yield Choose(["Let's try the crowded place downtown", "Let's stay in tonight", "Ask Adam what he prefers"], f"Your plan for tonight? ({gut_feeling(p)})")
    act = ACTIONS[(1, 0, 2)[c]]
    pe = PAYOFF_EMMA[(act, ADAM_TYPE)]
    pa = PAYOFF_ADAM[(act, ADAM_TYPE)]
    st.outcomes["surprise"] = {"proposal": act, "belief": p, "eu": eu, "best": best, "payoff": (pe, pa),
                               "clues": len(story.clues), "facts": len(story.facts)}
    if act == "home":
        yield Fx("heart", "both", 3)
        yield Sfx("good")
        yield A("Home. Yes. Perfect! ...I mean, sure, if that's what you want.", "happy")
        yield A("Be at the table at seven. And don't peek.", "blush")
    elif act == "restaurant":
        yield Emote("adam", "surprised", 4)
        yield A("A restaurant? On a Sunday? With... people?!", "surprised")
        yield A("Let me call. ...Oh no, fully booked. What a pity. Home it is!", "blush")
        yield E("Very convenient.", "neutral")
    else:
        yield A("Nice try. All I'll say: nothing crowded, nothing fancy. Table, seven o'clock.", "happy")
    yield Stat("emma", "mood", (pe - 2.5) * 4)
    yield Stat("adam", "mood", (pa - 2.5) * 4)
    story.count("sunday_ready")
    yield Journal("sun_surprise", "Sunday: Adam is still hiding something. Tonight at seven, at the table. I wonder what he has planned.")
    yield Flag("surprise_done")
    yield Walk("adam", 560, 280, False)
    yield Say("adam", "Give me a few minutes. Meet me at the dining table.", "happy")
