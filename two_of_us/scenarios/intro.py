"""Ouverture : vendredi soir. Court, pour laisser le joueur explorer."""
from scenarios.dsl import *


def run(ctx):
    yield Fade(1.0, 0.01)
    yield CardText("Friday evening", "Two idiots and one thermostat")
    yield Wait(2.6)
    yield CardText("")
    yield Fade(0.0, 0.9)
    yield N("Friday, 7 pm. Their first apartment. Half the boxes are open. The other half contain things nobody remembers buying.")
    yield A("That's it. Last box. We're officially homeowners!", "happy")
    yield E("Renters, Adam. We're officially renters.", "happy")
    yield E("Oh my god! our first home! Our first bills! Our first argument over absolutely nothing!", "happy")
    yield Emote("adam", "sad", 6)
    yield A("Speaking of arguments... WHY IS IT SO COLD IN HERE?", "sad")
    yield E("We've been here for thirty seconds.", "neutral")
    yield A("And I've suffered for thirty seconds.", "sad")
    yield A("A very nice, cold hotel, and 40 forks. Is the heating on strike or something..", "sad")
    yield E("I'll go look at the thermostat. Please don't sue the apartment.", "happy")
    yield Journal("fri_arrive", "First evening in our own place. Boxes everywhere, and Adam is cold.")
