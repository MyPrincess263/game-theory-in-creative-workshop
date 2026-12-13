"""Petits evenements (surtout narratifs, aucun nouveau jeu complexe) + transitions de jour.
Les choix de dialogue ici ne modifient PAS les stats : ils alimentent la memoire narrative."""
from scenarios.dsl import *

NIGHT_SPOT = {"emma": (250, 300), "adam": (130, 300)}


# ------------------------------------------------------------------ A : la voisine
def visitor(ctx):
    story = ctx.state.story
    yield Sfx("door_knock")
    yield N("Knock knock. Right as you were heading to bed.")
    yield A("Was that... the door?", "surprised")
    i = yield reply("I'll get it.", "Pretend nobody's home.")
    if i == 1:
        yield A("They can see the lights. We live here. We can't hide.", "blush")
    yield N("From the hallway: 'Hi! 3B! Could I borrow your drill until Monday?'")
    yield A("I just unpacked the toolbox. I'm not giving away my drill on night one.", "surprised")
    j = yield reply("Lend it. Be neighborly.", "Say no, politely.", "Lend it, ask for cookies.")
    story.choose("visitor", j)
    if j == 1:
        yield E("Sorry, we're still unpacking. Maybe next week?", "neutral")
        yield A("See? We can do polite and firm.", "happy")
        yield Journal("fri_visitor", "The neighbor wanted our drill. We said no, politely. Adam looked relieved.")
    else:
        yield Remember("note", "neighbor_lent")
        yield E("Of course! Back Monday.", "happy")
        yield A("My drill... my beautiful drill.", "sad") if j == 0 else A("Cookies. Okay. That's a fair trade.", "happy")
        yield Journal("fri_visitor", "We lent our drill to 3B. Adam grieves. I'm hoping for cookies.")
    yield Remember("note", "visitor_done")


# ------------------------------------------------------------------ B : la panne
def outage(ctx):
    story = ctx.state.story
    yield TimeOfDay("outage")          # power_down + musique qui s'efface : joues par le moteur
    yield Wait(1.0)
    yield A("Okay. Nobody panic. Who's panicking?", "surprised")
    yield E("Nobody is panicking. You are squeezing my arm.", "happy")
    i = yield reply("Light the emergency candles.", "Tell stories in the dark.", "Check the fuse box.")
    if i == 2:
        yield A("Flipped the wrong switch. The fridge just screamed.", "surprised")
        yield E("It's just a fridge, Adam.", "happy")
    if i == 0:
        yield Flag("deco_candles")
        yield Sfx("match_strike")
        yield N("Two candles, one lighter, zero emergencies.")
    if i == 1:
        yield A("Okay. Story. Once upon a time there was a thermostat...", "happy")
        yield E("It was a tragedy.", "happy")
    yield Fx("heart", "both", 2)
    yield A("Honestly? This is my favorite kind of evening. No plans, no crowds. Just us.", "blush")
    yield Remember("fact", "quiet")
    yield Remember("fact", "crowds")
    yield E("Mine too.", "blush")
    yield TimeOfDay("night")           # power_up : joue par le moteur
    yield N("The lights flicker back on.")
    if i == 0:
        yield A("We should keep those candles. For emergencies.", "blush")
        yield Journal("sat_outage", "The power went out. We sat by candlelight and it was perfect. Adam wants to keep the candles 'for emergencies'.")
    else:
        yield Journal("sat_outage", "The power went out. We ended up laughing in the dark. Adam says it's his favorite kind of evening.")
    yield Remember("note", "outage_done")


# ------------------------------------------------------------------ C : la plante cassee
def broken_plant(ctx):
    story = ctx.state.story
    yield Walk("adam", 312, 150, True)
    yield Face("adam", "right")
    yield Shake(4, 0.5)
    yield Furn("plant", "broken")      # plant_crash : joue par le moteur
    yield Emote("adam", "surprised", 5)
    yield A("Gerald! No, no, no. I was just moving the shelf!", "surprised")
    j = yield reply("It's okay. We'll fix him.", "You broke Gerald.", "I'll help you replant him.")
    story.choose("plant", j)
    if j == 0:
        yield A("Thank you. I felt terrible for about four seconds.", "blush")
    elif j == 1:
        yield A("I know. I'm a plant murderer. I'll live with it.", "sad")
        yield E("Okay, okay. Accidents happen.", "neutral")
    else:
        yield A("Together? Okay. Gloves on. Gerald deserves a team.", "happy")
    yield A("He stays like that until we repair him. I'm... not great with soil.", "blush")
    yield Journal("sat_plant", "Adam broke Gerald while moving furniture. We still need to replant him.")


def repair_plant(ctx):
    story = ctx.state.story
    i = yield Choose(["Replant Gerald now", "Later"], "Gerald is lying in a pile of soil.")
    if i == 1:
        yield E("Poor Gerald. Soon.", "sad")
        return
    yield Fx("dust", "emma", 3)
    yield Furn("plant", "mended")      # plant_repot : joue par le moteur
    story.count("plant_repaired")
    yield Fx("heart", "emma", 2)
    yield E("There. A bit of tape and a new pot. He looks brave.", "happy")
    if story.choice("plant") == 1:
        yield E("(You still owe me a plant, Adam.)", "neutral")
    yield Journal("sat_plant2", "We repaired Gerald with tape and optimism.")


# ------------------------------------------------------------------ D : la lettre cachee
def hidden_letter(ctx):
    story = ctx.state.story
    yield Sfx("paper_rustle")
    yield N("Behind the batteries, a letter, soft from being handled. It starts with your name.")
    yield A("Emma -", "neutral")
    yield A("I've walked past this building for three years. It's on the street where we had our first date.", "neutral")
    yield A("I told myself that if I ever found a place here, I'd ask you to share it.", "neutral")
    yield A("I keep writing something for Sunday and tearing it up. I'm better at gestures than speeches.", "neutral")
    yield A("Whatever happens, I just want this place to feel like ours.", "neutral")
    yield Emote("emma", "blush", 5)
    yield E("...He's planning something.", "blush")
    yield Remember("clue", "letter")
    yield Journal("sat_letter", "I found a letter from Adam. This apartment matters to him more than he says.")


# ------------------------------------------------------------------ fins de journee
def end_day(ctx):
    st = ctx.state
    story = st.story
    day = story.day
    if day == 0:
        if not story.has("visitor_done"):
            yield from visitor(ctx)
        watered = story.has("watered0")
        yield from day_card("Saturday morning", "Learning to share", SetDay(1), TimeOfDay("morning"),
                            Place("emma", *NIGHT_SPOT["emma"]), Place("adam", 330, 200),
                            Furn("plant", "ok" if watered else "droopy"), Furn("boxes", "2" if int(ctx.world.get("boxes").state) > 2 else ctx.world.get("boxes").state),
                            Furn("temp", str(st.outcomes.get("thermostat", {}).get("temp", 18))))
        yield from broken_plant(ctx)
        yield A("Sorry about Gerald. Okay! Today is chores and groceries. Teamwork?", "neutral")
        yield Save()
    elif day == 1:
        if not story.has("outage_done"):
            yield from outage(ctx)
        yield from day_card("Sunday", "Something is coming", SetDay(2), TimeOfDay("afternoon"),
                            Place("emma", *NIGHT_SPOT["emma"]), Place("adam", 330, 250))
        yield A("Good morning! Big day. I'm... doing things. Quietly.", "blush")
        yield Journal("sun_arrive", "Sunday. Adam has been whispering on the phone all morning.")
        yield Save()
