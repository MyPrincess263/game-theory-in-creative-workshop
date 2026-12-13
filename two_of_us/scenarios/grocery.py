"""Samedi 2 : Le budget des courses -> VOTE DE BORDA, VOTE STRATEGIQUE, DECISION COLLECTIVE.
4 paniers, le budget n'en permet que 2. Chacun classe les 4 (3-2-1-0 points). Egalite : les besoins avant les envies."""
import itertools
from scenarios.dsl import *

ITEMS = ["essentials", "basics", "fresh", "treats"]          # ordre = priorite en cas d'egalite
LABEL = {"essentials": "Essentials (milk, bread, eggs)", "basics": "Home basics (soap, bulbs)",
         "fresh": "Fresh food (veggies, fruit)", "treats": "Weekend treats (dessert, snacks)"}
SHORT = {"essentials": "the essentials", "basics": "home basics", "fresh": "fresh food", "treats": "weekend treats"}
ADAM_BALLOT = ["essentials", "basics", "fresh", "treats"]     # classement sincere d'Adam (inconnu d'Emma tant qu'elle ne l'a pas decouvert)
UTIL_EMMA = {"treats": 4, "fresh": 3, "essentials": 2, "basics": 1}
UTIL_ADAM = {"essentials": 4, "basics": 3, "fresh": 2, "treats": 1}
BUDGET = 2


def borda(ballots):
    pts = {i: 0 for i in ITEMS}
    for b in ballots:
        for rank, item in enumerate(b):
            pts[item] += len(ITEMS) - 1 - rank
    winners = sorted(ITEMS, key=lambda i: (-pts[i], ITEMS.index(i)))[:BUDGET]
    return pts, winners


def utility(util, winners):
    return sum(util[w] for w in winners)


def best_ballots(adam_ballot=ADAM_BALLOT):
    """Meilleure reponse d'Emma : parmi les 24 classements, ceux qui maximisent son utilite."""
    scored = [(utility(UTIL_EMMA, borda([list(p), adam_ballot])[1]), list(p)) for p in itertools.permutations(ITEMS)]
    top = max(s for s, _ in scored)
    return top, [b for s, b in scored if s == top]


assert borda([["essentials", "basics", "fresh", "treats"]] * 2)[1] == ["essentials", "basics"]


def run(ctx):
    st, story = ctx.state, ctx.state.story
    yield Walk("emma", 415, 134, False)
    yield Walk("adam", 440, 138, True)
    yield Face("emma", "up")
    yield Face("adam", "up")
    yield Sfx("fridge_open")
    yield A("We should buy the essentials first.", "neutral")
    yield E("And snacks. Snacks are essential to my survival.", "happy")
    yield A("We have a budget, Emma.", "surprised")
    yield E("I have priorities, Adam.", "neutral")
    yield A("Our bank account is currently crying.", "sad")
    yield N("Budget check: two baskets out of four. The snacks are in danger.")
    asked, listed = False, story.has_clue("list")
    while True:
        opts = ["Okay, let's vote."]
        if not asked:
            opts.append("Ask what matters most to him")
        if not story.has_clue("list"):
            opts.append("Check the list on the fridge")
        i = yield Choose(opts, "How do you want to handle it?")
        if opts[i].startswith("Ask"):
            asked = True
            yield E("What matters most to you?", "neutral")
            yield A("Honestly? The essentials. I looked at the account and... it's tight.", "sad")
            yield Remember("fact", "budget")
            story.count("questions")
            continue
        if opts[i].startswith("Check"):
            yield E("You wrote a list. Let me see.", "neutral")
            yield from read_list(ctx)
            continue
        break
    known = story.knows("budget") or story.has_clue("list")
    if known:
        yield E("(Essentials, then home stuff. I know how he ranks things.)", "neutral")
    remaining, ballot = list(ITEMS), []
    for place in ("first", "second", "third"):
        i = yield Choose([LABEL[x] for x in remaining], f"Your ballot: what goes {place}?")
        ballot.append(remaining.pop(i))
    ballot.append(remaining[0])
    yield Sfx("paper_rustle")
    yield N("Adam folds his ballot so Emma can't see it. They open them together.")
    pts, winners = borda([ballot, ADAM_BALLOT])
    top, best = best_ballots()
    ue, ua = utility(UTIL_EMMA, winners), utility(UTIL_ADAM, winners)
    st.outcomes["grocery"] = {"ballot": ballot, "adam_ballot": ADAM_BALLOT, "points": pts, "winners": winners,
                              "utility": (ue, ua), "payoff": (ue, ua), "best_utility": top, "was_best": ballot in best, "payoff_best": top}
    yield Sfx("drumroll")
    yield Sfx("good", 1.1)
    yield A(f"Tally: {SHORT[winners[0]]} and {SHORT[winners[1]]}.", "neutral")
    for w in winners:
        yield Flag("bought_" + w)
    if "treats" in winners:
        yield E("WE GOT TREATS! This is what financial freedom feels like!", "happy")
        yield A("It's biscuits, Emma. Please remain calm.", "blush")
    elif "fresh" in winners:
        yield E("Fresh food. We're basically responsible adults now.", "happy")
        yield A("Don't get carried away. We still have unpacked boxes.", "happy")
    else:
        yield E("No treats? Fine. I'll just stare at the biscuits in the supermarket next time.", "sad")
        yield A("I'll buy you some next time. Please stop looking at me like that.", "blush")
    if "essentials" not in winners:
        yield A("NO ESSENTIALS?! What are we eating? Decorative candles?!", "surprised")
    yield Stat("emma", "mood", (ue - 5) * 2)
    yield Stat("adam", "mood", (ua - 5) * 2)
    yield Stat("both", "trust", 2)
    story.count("groceries_voted")
    yield Sfx("bag_rustle")
    yield A("Wait, I need to grab one more thing. Alone. Don't look in the bag.", "blush")
    yield Remember("clue", "bag")
    yield Emote("emma", "surprised", 3)
    yield Journal("sat_grocery", f"We could only afford two baskets: {SHORT[winners[0]]} and {SHORT[winners[1]]}. Adam sneaked a bag into the cart.")
    yield Flag("grocery_done")
    yield A("Let's call it a night when you're ready. Just tell me.", "neutral")


def read_list(ctx):
    story = ctx.state.story
    first = story.clue("list")
    yield Sfx("paper_rustle")
    yield N("Adam's handwriting: milk, bread, eggs, rice, dish soap. 'ESSENTIALS FIRST!!' is underlined twice.")
    yield N("Below, in smaller letters: 'candles (the good ones?)... the good pasta... ribbon??'")
    yield Remember("fact", "budget")
    yield Remember("clue", "list")
