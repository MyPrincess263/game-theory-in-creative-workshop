"""Petits raccourcis pour ecrire les dialogues vite et court."""
from scenarios.commands import *


def E(text, expr="neutral"):
    return Say("emma", text, expr)


def A(text, expr="neutral"):
    return Say("adam", text, expr)


def N(text):
    return Say("narrator", text)


def reply(*options):
    """Choix de dialogue d'Emma (le joueur)."""
    return Choose(list(options), "...", "emma")


def day_card(title, sub, *middle, hold=2.2):
    """Fondu au noir -> changements invisibles -> titre -> fondu retour."""
    yield Fade(1.0, 0.7)
    for c in middle:
        yield c
    yield CardText(title, sub)
    yield Wait(hold)
    yield CardText("")
    yield Fade(0.0, 0.8)
