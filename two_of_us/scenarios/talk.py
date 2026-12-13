"""Adam vit : il engage la conversation, commente l'appartement et se souvient (memoire narrative).
Aucune de ces repliques ne change les gains ni les strategies des scenarios."""
from scenarios.dsl import *
from scenarios import events, flow


def couch_not_yet(ctx):
    yield A("Hold on - I can't think in this cold. Thermostat first?", "sad")


# ----------------------------------------------------------------- conversations (initiees par Adam ou par "Discuter")
def _crowds(ctx):
    yield A("I don't really feel like going anywhere crowded tonight. Is that weird?", "neutral")
    i = yield reply("Not weird at all.", "We could go out anyway.", "A quiet night sounds great.")
    yield [A("Phew. I'll keep my quiet evenings, then.", "happy"), A("Maybe next weekend. Tonight my brain is full.", "blush"),
           A("Great. We think alike.", "happy")][i]
    yield Remember("fact", "crowds")
    yield Remember("fact", "quiet")


def _budget(ctx):
    yield A("I looked at our account. Groceries are going to be tight this week.", "sad")
    i = yield reply("We'll manage.", "We can skip the fancy stuff.", "You worry too much.")
    yield [A("That's the spirit.", "happy"), A("Essentials first. I like your thinking.", "happy"), A("Someone has to. It's my specialty.", "blush")][i]
    yield Remember("fact", "budget")


def _sunday(ctx):
    yield A("Keep Sunday evening free. For reasons. Don't ask.", "blush")
    i = yield reply("What reasons?", "I'm free.", "I'm suspicious.")
    yield [A("The... boring kind of reasons.", "blush"), A("Perfect. You're perfect.", "happy"), A("Good. Stay suspicious. It's good for you.", "happy")][i]
    yield Remember("clue", "deflect")


def _movie_nights(ctx):
    yield A("You know what? I could watch a movie with you every night.", "happy")
    yield E("Even the bad ones?", "happy")
    yield A("Especially the bad ones.", "blush")
    yield Remember("fact", "movies")


def _kitchen_mess(ctx):
    level = ctx.world.dishes
    if level == "clean":
        yield A("Look at this kitchen. Clean. Beautiful. We are functioning adults.", "happy")
        yield E("Don't get used to it.", "happy")
    else:
        yield A("The sink and I are no longer on speaking terms.", "neutral")
        yield E("What happened?", "surprised")
        yield A("It looked at me. I looked at it. Nobody moved.", "blush")



def _plant(ctx):
    if ctx.world.get("plant").state == "broken":
        yield A("Gerald is still lying down. I feel responsible.", "sad")
    else:
        yield A("Gerald looks great. I'm very proud of us.", "happy")


def _busy(ctx):
    yield Emote("adam", "surprised", 3)
    yield A("Oh! Hi! I wasn't doing anything suspicious.", "surprised")
    yield E("I didn't say you were.", "neutral")
    yield A("Good. Because my face is innocent and my phone is private.", "blush")

def _funny(ctx):
    jokes = [
        (
            "Remember when we packed 'misc'? Eighty percent cables.",
            "And one sock.",
            "That sock has seen more countries than we have."
        ),
        (
            "I tried to assemble the bookshelf yesterday.",
            "And?",
            "We now have a very expensive wooden rectangle."
        ),
        (
            "I think the plant is judging me.",
            "It's a plant, Adam.",
            "Exactly. It doesn't even have a job and it's judging me."
        ),
        (
            "Do you think we're good at being adults?",
            "Of course!",
            "We ate cereal for dinner yesterday. In the dark."
        ),
        (
            "I made a list of things we need to buy.",
            "How long is it?",
            "Three pages. I may have included a boat."
        )
    ]
    joke = jokes[ctx.rng.randrange(len(jokes))]
    yield A(joke[0], "happy")
    yield E(joke[1], "happy")
    yield A(joke[2], "blush")



# (id, condition, generateur, repetable?)
POOL = [
    ("crowds", lambda a: a.state.story.day == 0 and "thermostat_done" in a.state.flags and not a.state.story.knows("crowds"), _crowds, False),
    ("movies", lambda a: "movie_done" in a.state.flags and not a.state.story.knows("movies"), _movie_nights, False),
    ("budget", lambda a: a.state.story.day == 1 and not a.state.story.knows("budget"), _budget, False),
    ("sunday", lambda a: a.state.story.day == 1 and not a.state.story.has_clue("deflect"), _sunday, False),
    ("plant", lambda a: a.state.story.day == 1 and "dishes_done" in a.state.flags, _plant, False),
    ("kitchen", lambda a: a.state.story.day == 1 and "dishes_done" in a.state.flags, _kitchen_mess, False),
    ("busy", lambda a: a.state.story.day == 2 and "surprise_done" not in a.state.flags, _busy, False),
    ("funny", lambda a: True, _funny, False),
]


def pick(app):
    done = app.state.story
    for pid, cond, fn, _ in POOL:
        if not done.has("talk_" + pid) and cond(app):
            return pid, fn
    return None


def initiated(app):
    p = pick(app)
    if not p:
        return None
    pid, fn = p

    def run(ctx):
        ctx.state.story.note("talk_" + pid)
        yield from fn(ctx)
        if pid == "busy":
            yield E("You're hiding something...", "neutral")
            i = yield Choose(["Ask anyway", "Later"], "Do you press him?")
            if i == 0:
                from scenarios import surprise
                yield from surprise.run(ctx)
    return run


# ----------------------------------------------------------------- zones : reactions quand Emma se deplace
def zone_kitchen(ctx):
    day = ctx.state.story.day
    yield A(["Oh, you're here. Can you help me with something? ...Kidding. Mostly.",
             "Oh, you're here. Coffee? I'm still figuring out the machine.",
             "Oh! Hi. Nothing to see in here. Just... kitchen things."][day], "happy" if day < 2 else "blush")


def zone_sofa(ctx):
    yield A("Movie night? Or are we going to argue about the board game again?", "happy")


# ----------------------------------------------------------------- "parler a Adam" (touche E)
def run(ctx):
    st = ctx.state
    story = st.story
    if story.day == 2 and "surprise_done" not in st.flags:
        from scenarios import surprise
        yield from surprise.run(ctx)
        return
    opts = ["Chat"]
    if story.day >= 1:
        opts.append("What's the plan for Sunday?")
    ready = flow.can_end_day(st)
    if ready:
        opts.append("Call it a night")
    opts.append("Never mind")
    yield A("Hey. What's up?", "happy")
    i = yield Choose(opts, "What do you say?", "emma")
    label = opts[i]
    if label == "Chat":
        p = pick(ctx)
        if p:
            pid, fn = p
            story.note("talk_" + pid)
            yield from fn(ctx)
        else:
            yield A(["Honestly, I like this place.", "I'm happy. That's all. That's the whole thing.", "Want to do something dumb together?"][story.n("chat") % 3], "happy")
            story.count("chat")
    elif label.startswith("What's the plan"):
        story.count("questions")
        yield A(["Plan? What plan? There's no plan.", "I'm not telling. Ask again and I'll tell you less.",
                 "You are relentless. I love and fear it."][story.n("sunday_asks") % 3], "blush")
        story.count("sunday_asks")
        yield Remember("clue", "deflect")
    elif label == "Call it a night":
        yield A("Sure. Tomorrow is another decision-filled day.", "happy")
        yield from events.end_day(ctx)
