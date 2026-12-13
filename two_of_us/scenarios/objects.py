"""Interactions facultatives avec les objets de l'appartement : souvenirs, indices, soin de la plante."""
import math
from scenarios.dsl import *
from scenarios import events, flavor, flow


def adam_near(ctx, d=95):
    return math.hypot(ctx.adam.x - ctx.emma.x, ctx.adam.y - ctx.emma.y) < d


def caught(ctx):
    """Adam surprend Emma en train de fouiller : il bloque l'indice, mais elle peut retenter quand il s'eloigne."""
    story = ctx.state.story
    yield Sfx("caught")
    yield Emote("adam", "surprised", 3)
    yield A("Wait... were you looking through my things?", "surprised")
    i = yield reply("Just looking for the remote.", "Sorry! Is it a secret?", "What are you hiding?")
    yield [A("The remote is on the sofa. Where it always is.", "blush"), A("Not a secret! A... surprise-free zone.", "blush"),
           A("Nothing! Absolutely nothing. Go... do something else.", "blush")][i]
    story.count("questions")
    story.count("caught_snooping")


def boxes(ctx):
    story = ctx.state.story
    n = story.n("box_looks")
    story.count("box_looks")
    lines = [E("Box marked 'misc'. Inside: 14 cables, one sock, no explanation.", "neutral"),
             A("I found my old school ID. I look like a startled owl.", "happy"),
             E("Our first moving-day photo. You're holding a lamp like a trophy.", "happy")]
    yield lines[n % 3]


def fridge(ctx):
    story = ctx.state.story
    yield Sfx("fridge_open")
    if not story.has_clue("list"):
        yield from caught_or(ctx, None, _read_list)
        return
    yield from flavor.lines_to_gen(ctx, "fridge")


def _read_list(ctx):
    from scenarios import grocery
    yield from grocery.read_list(ctx)


def caught_or(ctx, clue, fn):
    if clue and adam_near(ctx) and not ctx.state.story.has_clue(clue):
        yield from caught(ctx)
    else:
        yield from fn(ctx)


def bookshelf(ctx):
    n = ctx.state.story.n("shelf_looks")
    ctx.state.story.count("shelf_looks")
    L = [[E("Adam's sci-fi next to my cookbooks. It looks like two countries sharing a border.", "happy")],
         [A("Those cookbooks have never been opened.", "happy"), E("They have potential.", "neutral")],
         [E("He underlined half of this novel. I'd never dare.", "neutral")]]
    yield from L[n % 3]


def photo(ctx):
    ctx.state.story.remember("first_date")
    yield E("Our first date at the cafe on the corner. It rained the whole time.", "happy")
    yield E("You had a tiny umbrella. I laughed for ten minutes.", "blush")
    yield Journal("memory_photo", "The photo: our first date at the cafe on the corner. It rained. I laughed at his umbrella.")


def calendar(ctx):
    story = ctx.state.story
    yield E("Friday: unpack. Saturday: chores and groceries.", "neutral")
    yield E("Sunday, 7 pm: a star, and 'Don't ask!' in Adam's handwriting.", "surprised")
    if not story.has_clue("calendar"):
        yield Remember("clue", "calendar")
        if adam_near(ctx):
            yield A("That's just a calendar. A completely normal calendar.", "blush")


def phone(ctx):
    story = ctx.state.story
    if story.day == 0:
        yield N("Adam's phone. Mom: 'How's the apartment? Send photos!' 12 unread.")
        yield E("(She's going to love the couch.)", "happy")
        return
    if not story.has_clue("phone") and adam_near(ctx):
        yield from caught(ctx)
        return
    yield Sfx("phone_buzz")
    yield N("Nora: 'Did you finish the box yet? Sunday is going to be perfect.'")
    yield N("Adam: 'Almost. Hiding it where she won't look.'")
    yield E("A box?", "surprised")
    yield Remember("clue", "phone")


def drawers(ctx):
    story = ctx.state.story
    first = not story.has_clue("drawer")
    if first:
        if adam_near(ctx):
            yield from caught(ctx)
            return
        yield Sfx("drawer")
        yield N("Batteries, takeout menus, and a bundle of old ticket stubs tied with string. Next to them, a napkin with a bad drawing of a cat.")
        yield E("He kept all of these?", "blush")
        yield Remember("clue", "drawer")
        return
    if story.day >= 1 and not story.has_clue("letter"):
        if adam_near(ctx):
            yield from caught(ctx)
            return
        yield from events.hidden_letter(ctx)
        return
    yield E("Batteries, menus, and things I'm not supposed to look at twice.", "neutral")


def plant(ctx):
    story = ctx.state.story
    p = ctx.world.get("plant").state
    if p == "broken":
        yield from events.repair_plant(ctx)
        return
    key = f"watered{story.day}"
    if story.has(key):
        yield E("Gerald is doing great. Don't hover.", "happy")
        return
    i = yield Choose(["Water Gerald", "Leave him be"], "Gerald looks a bit thirsty." if p == "droopy" else "Gerald is doing fine.")
    if i == 0:
        yield Sfx("water_pour")
        yield Fx("bubble", "emma", 3)
        story.note(key)
        if p == "droopy":
            yield Furn("plant", "ok")
        yield E("There you go, Gerald.", "happy")
        story.count("plant_care")


HANDLERS = {"boxes": boxes, "fridge": fridge, "bookshelf": bookshelf, "photo": photo, "calendar": calendar,
            "phone": phone, "sideboard": drawers, "plant": plant}


def interact(app, oid):
    fn = flow.scenario_for(app, oid)
    if fn:
        return fn
    if oid in HANDLERS:
        return HANDLERS[oid]
    n = app.flav.get(oid, 0)
    app.flav[oid] = n + 1
    lines = flavor.lines_for(app, oid, n)
    return lambda ctx: (yield from lines)
