"""Vendredi 3 : La telecommande - 'Tu choisis toujours !' -> SOMME NULLE, STRATEGIES MIXTES, ALEATOIRE.
Emma cache la telecommande sous le coussin gauche ou droit ; Adam devine. S'il trouve, il choisit le film.
Gains (Emma, Adam) : meme cote = (-1, +1) ; cote different = (+1, -1). Pas de Nash pur ; mixte = 50/50."""
from game_theory import Game2x2
from scenarios.dsl import *

REMOTE_GAME = Game2x2(("left", "right"), ("left", "right"), {
    ("left", "left"): (-1, 1), ("right", "right"): (-1, 1),
    ("left", "right"): (1, -1), ("right", "left"): (1, -1),
})
assert REMOTE_GAME.is_zero_sum() and REMOTE_GAME.pure_nash() == []
assert REMOTE_GAME.mixed_nash() == (0.5, 0.5)
SIDE = {"left": "the left cushion", "right": "the right cushion"}
WIN_AT, MAX_ROUNDS = 3, 5


def adam_guess(ctx, emma_picks):
    """Adam n'utilise QUE ce qu'il a vu : les cachettes d'Emma des tours deja joues (jeu fictif)."""
    if len(emma_picks) >= 2:
        l, r = emma_picks.count("left"), emma_picks.count("right")
        if l != r and ctx.rng.random() < 0.8:
            return ("left" if l > r else "right"), "exploit"
    return ctx.rng.choice(["left", "right"]), "random"


def run(ctx):
    st = ctx.state
    yield Walk("emma", 168, 262, False)
    yield Walk("adam", 224, 262, True)
    yield Face("emma", "up")
    yield Face("adam", "up")
    yield A("Okay, but who picks WHAT we watch? There's only one remote.", "neutral")
    yield E("Easy. I hide it under a cushion, you guess. Best of five.", "happy")
    yield A("If I find it, I choose. If not, you do. Deal.", "happy")
    e_picks, a_guesses, e_pts, a_pts, coins = [], [], 0, 0, 0
    for rnd in range(1, MAX_ROUNDS + 1):
        c = yield Choose(["Left cushion", "Right cushion", "Let a coin decide"], f"Round {rnd}. Where does the remote go?")
        if c == 2:
            coins += 1
            pick = ctx.rng.choice(["left", "right"])
            yield Sfx("coin_flip")
            yield N(f"Emma flips a coin. {'Heads' if pick == 'left' else 'Tails'}: {SIDE[pick]}.")
        else:
            pick = ("left", "right")[c]
        guess, mode = adam_guess(ctx, e_picks)
        streak = len(e_picks) >= 2 and e_picks[-1] == e_picks[-2] == pick
        if mode == "exploit" and not streak:
            yield A("Hmm. I think I know where you like to hide things.", "neutral")
        elif mode == "random" and rnd > 2:
            yield A("Hmm. You're hard to read. I'll try something different this time.", "neutral")
        e_picks.append(pick)
        a_guesses.append(guess)
        st.history.append({"scenario": "remote", "round": rnd, "emma": pick, "adam": guess})
        pe, pa = REMOTE_GAME.payoff(pick, guess)
        yield Sfx("cushion")
        yield N(f"Adam lifts {SIDE[guess]}...")
        if pa > 0:
            a_pts += 1
            yield Sfx("found", 0.35)
            yield Emote("adam", "happy", 3)
            if streak:
                yield A("Again? I knew you were going to choose that.", "happy")
            elif len(e_picks) >= 3 and e_picks.count(pick) == len(e_picks):
                yield A("You're getting very predictable.", "happy")
            else:
                yield A("Found it!Ha! HA!", "happy")
        else:
            e_pts += 1
            yield Sfx("good")
            yield Sfx("womp", 0.5)
            yield Emote("emma", "happy", 3)
            yield A("Empty?! But you always...", "surprised") if len(e_picks) >= 3 else A("Nothing! Where is it?", "surprised")
        yield Wait(0.2)
        if e_pts == WIN_AT or a_pts == WIN_AT:
            break
    emma_won = e_pts > a_pts
    yield Stat("emma" if emma_won else "adam", "mood", 4)
    yield Stat("adam" if emma_won else "emma", "mood", -3)
    if coins:
        st.story.count("used_coin", coins)
    if emma_won:
        yield E(f"{e_pts} to {a_pts}. Tonight we watch what I want.", "happy")
        yield A("Fine. But I'm picking the next one. And the snacks.", "blush")
    else:
        yield A(f"{a_pts} to {e_pts}. I choose! Something with robots.", "happy")
        yield E("You had a plan the whole time, didn't you.", "surprised")
    st.outcomes["remote"] = {"emma_picks": e_picks, "adam_guesses": a_guesses, "emma_pts": e_pts, "adam_pts": a_pts, "coins": coins,
                             "winner": "emma" if emma_won else "adam", "payoff": (e_pts - a_pts, a_pts - e_pts)}
    yield Journal("fri_remote", "I won the remote war. Adam is planning revenge." if emma_won else "Adam found the remote. He chose robots.")
    yield Flag("remote_done")
    yield A("Okay, that's enough democracy for one night. Ask me when you want to call it a night.", "happy")
