"""Vendredi 2 : Sur le canape - 'On regarde quoi ?' -> COORDINATION, plusieurs Nash, meilleures reponses.
Gains (Emma, Adam) : film/film=(3,4) ; jeu/jeu=(4,3) ; desaccord=(0,0)."""
from game_theory import Game2x2
from scenarios.dsl import *
from scenarios import remote

MOVIE_GAME = Game2x2(("movie", "board"), ("movie", "board"), {
    ("movie", "movie"): (3, 4), ("board", "board"): (4, 3),
    ("movie", "board"): (0, 0), ("board", "movie"): (0, 0),
})
assert set(MOVIE_GAME.pure_nash()) == {("movie", "movie"), ("board", "board")}
assert MOVIE_GAME.dominant_action(0) is None and MOVIE_GAME.dominant_action(1) is None
NAME = {"movie": "the movie", "board": "the board game"}


def adam_pick(ctx, asked, last_emma):
    """Adam n'a que les infos legitimes : ses gouts, son humeur, et ce qu'Emma a joue au tour precedent."""
    if last_emma is not None:
        return last_emma if ctx.rng.random() < 0.7 else "movie"
    p = 0.8 if asked else 0.65
    if ctx.state.stats["adam"]["mood"] < 40:
        p = max(p, 0.75)
    return "movie" if ctx.rng.random() < p else "board"


def run(ctx):
    st = ctx.state
    yield Walk("emma", 168, 262, False)
    yield Walk("adam", 224, 262, True)
    yield Face("emma", "up")
    yield Face("adam", "up")
    yield A("I bought popcorn. Please tell me we're watching a movie. Three dollars are gone..", "happy")
    yield E("I was thinking about playing something together.", "neutral")
    yield A("You know what? We really need to agree on something in this apartment.", "surprised")
    asked = cinema = False
    last_emma, rounds = None, 0
    while True:
        rounds += 1
        options = ["Movie night", "Board game"]
        if rounds == 1 and not cinema:
            options.append("Suggest the cinema instead")
        if rounds == 1 and not asked:
            options.append("Ask what he really wants")
        i = yield Choose(options, "Popcorn in one hand, the box of a board game in the other. What do you pick?" if rounds == 1 else "Round two. Be honest this time.")
        label = options[i]
        if label.startswith("Suggest"):
            cinema = True
            rounds -= 1
            yield E("Or... we could go out? Real cinema, real people.", "neutral")
            yield A("On a Friday night? Queues, crowds, someone's phone lighting up?", "surprised")
            yield A("I don't really feel like going somewhere crowded tonight. Quiet night in. That's my whole plan.", "neutral")
            yield Remember("fact", "crowds")
            yield Remember("fact", "quiet")
            continue
        if label.startswith("Ask"):
            asked = True
            rounds -= 1
            yield E("Seriously though. What do you want tonight?", "neutral")
            yield A("Movie. Popcorn's already in the bowl. But I'll play if you're really set on it.", "happy")
            continue
        e_pick = ("movie", "board")[i]
        a_pick = adam_pick(ctx, asked, last_emma)
        pe, pa = MOVIE_GAME.payoff(e_pick, a_pick)
        st.history.append({"scenario": "movie", "round": rounds, "emma": e_pick, "adam": a_pick})
        st.story.count("movie_picks" if e_pick == "movie" else "board_picks")
        yield N(f"On three: Emma reaches for {NAME[e_pick]}. Adam reaches for {NAME[a_pick]}.")
        if e_pick == a_pick:
            yield Sfx("good")
            if e_pick == "movie":
                yield Sfx("popcorn", 0.5)
            else:
                yield Sfx("dice", 0.5)
            yield Stat("emma", "mood", (pe - 2) * 4)
            yield Stat("adam", "mood", (pa - 2) * 4)
            yield Stat("both", "love", 3)
            yield Stat("both", "trust", 3)
            yield Fx("heart", "both", 3)
            if e_pick == "movie":
                yield Flag("deco_popcorn")
                yield E("Fine. Movie. But I pick the blanket. Since it's the only power I have in this relationship.", "blush")
                yield A("Deal. Scoot over, you're hogging the popcorn.", "happy")
            else:
                yield Flag("deco_board")
                yield A("Board game?! Okay... but I'm warning you, I take this seriously.", "blush")
                yield E("You're holding the popcorn like it's a trophy.", "happy")
            st.outcomes["movie"] = {"final": e_pick, "rounds": rounds, "payoff": (pe, pa)}
            break
        yield Shake(3, 0.4)
        yield Sfx("bad")
        yield Stat("both", "mood", -3)
        yield Fx("question", "both", 1)
        if rounds >= 2:
            yield Flag("deco_popcorn")
            yield Flag("deco_board")
            yield Sfx("popcorn", 0.3)
            yield Sfx("dice", 1.2)
            yield Stat("both", "trust", -1)
            yield Emote("emma", "blush", 4)
            yield Emote("adam", "blush", 4)
            yield A("Okay. Two trailers and one very confusing round of the board game. Compromise?", "blush")
            yield E("We'll call it a 'cultural evening'.", "happy")
            st.outcomes["movie"] = {"final": "both", "rounds": rounds, "payoff": (1, 1)}
            break
        last_emma = e_pick
        yield N("A standoff. Popcorn in one hand. Board game in the other. Nobody blinks.")
        yield A("We are two grown adults pointing snacks at each other like it's a duel. Narrator, say something.", "surprised")
        yield E("Again. Same time, no peeking.", "happy")
    st.story.count("compromises", 1 if st.outcomes["movie"]["final"] == "both" else 0)
    yield A("Honestly? Movie nights are my favorite thing. Even the bad ones.", "happy")
    yield Remember("fact", "movies")
    final = st.outcomes["movie"]["final"]
    yield Journal("fri_movie", {"movie": "We picked a movie. Adam held the popcorn like a trophy.",
                                "board": "I got my board game. Adam is taking it very seriously.",
                                "both": "Movie and board game, both half-done. Compromise, technically."}[final])
    yield Flag("movie_done")
    yield from remote.run(ctx)
