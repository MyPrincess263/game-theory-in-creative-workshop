"""Dimanche 2 : Le defi du week-end - 'Planifions notre avenir !' -> CHASSE AU CERF (Stag Hunt) + POULE MOUILLEE (Chicken),
puis la revelation. La fin depend d'evenements precis (indices trouves, corvees, plante, voisine...), pas d'un score unique."""
from game_theory import Game2x2
from scenarios.dsl import *

STAG_GAME = Game2x2(("stag", "hare"), ("stag", "hare"), {
    ("stag", "stag"): (4, 4), ("stag", "hare"): (0, 3), ("hare", "stag"): (3, 0), ("hare", "hare"): (3, 3)})
assert set(STAG_GAME.pure_nash()) == {("stag", "stag"), ("hare", "hare")}
assert STAG_GAME.pareto_optimal("stag", "stag") and not STAG_GAME.pareto_optimal("hare", "hare")

CHICKEN_GAME = Game2x2(("hold", "yield"), ("hold", "yield"), {
    ("hold", "hold"): (0, 0), ("hold", "yield"): (4, 1), ("yield", "hold"): (1, 4), ("yield", "yield"): (3, 3)})
assert set(CHICKEN_GAME.pure_nash()) == {("hold", "yield"), ("yield", "hold")}

TABLE = {"emma": (450, 262), "adam": (586, 262)}


def adam_stag_probability(st, reassured):
    """Adam n'utilise que sa confiance et son humeur (modele existant). 'Reassured' = Emma a demande, il s'engage (cheap talk)."""
    a = st.stats["adam"]
    p = 0.3 + a["trust"] * 0.006 + (a["mood"] - 50) * 0.002
    return max(0.2, min(0.9, p + (0.15 if reassured else 0)))


def adam_hold_probability(st):
    """Adam a observe les corvees d'Emma (historique) : il se montre plus ferme si elle a souvent esquive."""
    hist = [h for h in st.history if h["scenario"] == "dishes"]
    avoids = sum(1 for h in hist if h["emma"] == "avoid")
    washes = len(hist) - avoids
    return max(0.15, min(0.7, 0.4 + 0.08 * avoids - 0.08 * washes))


def run(ctx):
    st, story = ctx.state, ctx.state.story
    out = st.outcomes
    yield from day_card("Sunday evening", "Seven o'clock", TimeOfDay("evening"), Place("emma", *TABLE["emma"]), Place("adam", *TABLE["adam"]), hold=2.0)
    yield Face("emma", "right")
    yield Face("adam", "left")
    yield A("I was thinking about something...", "neutral")
    yield A("These two days made me realize that living together involves a LOT of decisions.", "neutral")
    yield E("Like what to eat, where to put the couch, and why you think 18 degrees is a human rights violation.", "happy")
    t = out.get("thermostat", {})
    if t:
        yield A(f"The thermostat. We ended up at {t['temp']}. I still haven't recovered.", "happy")
    if out.get("dishes", {}).get("helped", 0) >= 3:
        yield A("The dishes. Four rounds, and you showed up every time. I might actually marry you again.", "happy")
    elif out.get("dishes"):
        yield A("The dishes. Our relationship survived. The plates are still recovering.", "blush")
    yield A("But I think we're getting pretty good at this. Two quick decisions. Ready?", "happy")

    # ---------- A : chasse au cerf
    yield A("One. I want a Sunday jar. Every week we both put something aside for a trip. Both of us, or it doesn't work.", "neutral")
    reassured = False
    while True:
        opts = ["I'm in. Both of us.", "Let's keep our own savings for now."]
        if not reassured:
            opts.append("Are you really in?")
        i = yield Choose(opts, "What do you say?")
        if i == 2:
            reassured = True
            yield E("Are you really in?", "neutral")
            yield A("If you are, I am. Fully. Scout's honor.", "happy")
            continue
        break
    e1 = ("stag", "hare")[i]
    a1 = "stag" if ctx.rng.random() < adam_stag_probability(st, reassured) else "hare"
    st.history.append({"scenario": "stag", "emma": e1, "adam": a1})
    p1 = STAG_GAME.payoff(e1, a1)
    yield N(f"Emma says {'yes' if e1 == 'stag' else 'not yet'}. Adam says {'yes' if a1 == 'stag' else 'not yet'}.")
    if (e1, a1) == ("stag", "stag"):
        yield Fx("heart", "both", 4)
        yield Sfx("good")
        yield Stat("both", "love", 5)
        yield Stat("both", "trust", 5)
        yield A("The Sunday jar. Official.", "happy")
    elif (e1, a1) == ("stag", "hare"):
        yield Sfx("bad")
        yield A("I... may have wanted to keep my money flexible. Sorry. That wasn't fair to you.", "sad")
        yield Stat("emma", "trust", -4)
    elif (e1, a1) == ("hare", "stag"):
        yield Sfx("bad")
        yield A("Oh. I put something in the jar. Alone. It's okay. It's... okay.", "sad")
        yield Stat("adam", "trust", -4)
    else:
        yield A("Safe. Practical. A little lonely.", "neutral")
    # ---------- B : poule mouillee
    yield A("Two. There's one free corner by the window. I want a desk. You want a reading nook.", "neutral")
    yield E("I do. It's a very good corner.", "happy")
    i = yield Choose(["Hold my ground: it's my corner", "Let him have the corner"], "Who gets the corner?")
    e2 = ("hold", "yield")[i]
    a2 = "hold" if ctx.rng.random() < adam_hold_probability(st) else "yield"
    st.history.append({"scenario": "chicken", "emma": e2, "adam": a2})
    p2 = CHICKEN_GAME.payoff(e2, a2)
    if (e2, a2) == ("hold", "hold"):
        yield Shake(4, 0.5)
        yield Sfx("bad")
        yield E("It's MY corner!", "angry")
        yield A("It's MY desk!", "angry")
        yield N("A very serious argument about a very small corner. A lamp is involved.")
        yield A("...We're being ridiculous. Chair and desk, both. Squeeze in.", "blush")
        yield Flag("deco_nook_shared")
        nook = "shared"
    elif (e2, a2) == ("hold", "yield"):
        yield Flag("deco_nook_reading")
        yield A("Fine. The corner is yours. I'll work at the table like a medieval scribe.", "blush")
        nook = "reading"
    elif (e2, a2) == ("yield", "hold"):
        yield Flag("deco_nook_desk")
        yield E("Okay. Desk. But I get the window seat on weekends.", "neutral")
        yield A("Deal. Thank you. Really.", "happy")
        nook = "desk"
    else:
        yield Flag("deco_nook_shared")
        yield A("You first!", "blush")
        yield E("No, you first!", "blush")
        yield A("...Okay. Desk on one side, nook on the other.", "happy")
        nook = "shared"
    st.outcomes["finale"] = {"stag": (e1, a1), "chicken": (e2, a2), "nook": nook, "payoff": (p1[0] + p2[0], p1[1] + p2[1]),
                             "reassured": reassured}
    story.count("compromises", 1 if nook == "shared" else 0)
    # ---------- revelation
    yield A("Okay. Close your eyes. No peeking.", "blush")
    yield Fade(0.6, 0.6)
    yield Sfx("match_strike")
    yield Flag("deco_candles")
    yield Wait(0.8)
    yield Fade(0.0, 0.6)
    yield Sfx("reveal")
    yield A("Open.", "happy")
    yield N("Candles on the table. The good pasta. And in Adam's hands, a small wooden box tied with a ribbon.")
    clue_lines = [("list", "The list on the fridge. 'Candles', 'the good pasta'. I should have known."),
                  ("phone", "Nora's message. 'Did you finish the box yet?' It was this?"),
                  ("calendar", "Sunday, seven o'clock, with a star. I kept looking at it."),
                  ("drawer", "The ticket stubs in the drawer... they were for this.")]
    shown = 0
    for cid, line in clue_lines:
        if story.has_clue(cid) and shown < 2:
            yield E(line, "happy")
            shown += 1
    if story.has_clue("letter"):
        yield E("I read your letter. About the street. About walking past this building.", "blush")
        yield A("You READ it?! ...Okay. Good. That saves me a speech.", "blush")
    elif shown == 0:
        yield E("I had no idea! None!", "surprised")
        yield A("Good. That was the whole point.", "happy")
    yield A("It's a memory box. For our first weekend. For every weekend after.", "happy")
    yield Remember("memory", "box")
    items = [("The napkin from our first date. You drew a terrible cat on it.", "blush")]
    th = out.get("thermostat", {}).get("adam")
    items.append(("A sticky note: '20 degrees - negotiable.'" if out.get("thermostat", {}).get("temp") == 20 else
                  "A tiny snowflake sticker that says 'compromise?'", "happy"))
    mv = out.get("movie", {}).get("final")
    items.append(("One popcorn kernel, in a very small bag." if mv in ("movie", "both") else "A board-game die. 'Lucky six.'", "happy"))
    if out.get("dishes", {}).get("helped", 0) >= 2:
        items.append(("A laminated sponge: 'Co-Chef of Dishes.'", "happy"))
    else:
        items.append(("A coupon: 'One dish-washing, redeemable... eventually.'", "blush"))
    if ctx.world.get("plant").state == "mended":
        items.append(("A leaf from Gerald. He's doing great.", "happy"))
    elif ctx.world.get("plant").state == "broken":
        items.append(("A note: 'Replant Gerald?'", "sad"))
    if st.flags and "neighbor_lent" in st.story.notes:
        items.append(("A thank-you note from 3B, for the drill.", "happy"))
    for text, expr in items[:5]:
        yield Fx("star", "adam", 2)
        yield A(text, expr)
    yield A("Every Sunday, we make one decision together. Big or small. And we put a reminder of it in the box.", "happy")
    yield E("So... the thermostat is on the agenda next Sunday?", "happy")
    yield A("No. I've installed a lock.", "happy")
    yield E("YOU WHAT?!", "surprised")
    yield A("Just kidding. I love you.", "blush")
    if (e1, a1) == ("stag", "stag") and nook != "desk" and nook != "reading":
        yield E("A jar, a corner, a box. We're getting good at this.", "blush")
    elif (e1, a1) != ("stag", "stag"):
        yield E("We're still learning. But I like learning with you.", "blush")
    else:
        yield E("We're getting good at this. Slowly.", "blush")
    yield Fx("heart", "both", 6)
    yield Flag("deco_memory_box")
    yield Stat("both", "love", 6)
    yield Journal("sun_finale", "Adam made a memory box and a quiet dinner. Every Sunday, one decision together. That's our tradition now.")
    yield Flag("finale_done")
    yield Save()
    yield Fade(1.0, 1.0)
