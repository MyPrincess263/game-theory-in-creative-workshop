"""Progression du week-end : quel scenario s'ouvre sur quel objet, objectif affiche, avancement par jour."""
from scenarios import thermostat, couch, movie, dishes, grocery, finale

TASKS = {0: ("thermostat_done", "couch_done", "movie_done", "remote_done"),
         1: ("dishes_done", "grocery_done"),
         2: ("surprise_done", "finale_done")}
STAGE = ("Settling in", "Sharing the load", "What is Adam hiding?")


def scenario_for(app, oid):
    st = app.state
    fl, day = st.flags, st.story.day
    if day == 0:
        if oid == "thermostat" and "thermostat_done" not in fl:
            return thermostat.run
        if oid == "couch":
            if "thermostat_done" not in fl:
                from scenarios import talk
                return talk.couch_not_yet
            if "couch_done" not in fl:
                return couch.run
            if "movie_done" not in fl:
                return movie.run
    elif day == 1:
        if oid == "sink" and "dishes_done" not in fl and "kitchen" in st.unlocked:
            return dishes.run
        if oid == "fridge" and "dishes_done" in fl and "grocery_done" not in fl:
            return grocery.run
    elif day == 2:
        if oid == "table" and "surprise_done" in fl and "finale_done" not in fl:
            return finale.run
    return None


def can_end_day(st):
    d = st.story.day
    return (d == 0 and "remote_done" in st.flags) or (d == 1 and "grocery_done" in st.flags)


def progress(st):
    tasks = TASKS[st.story.day]
    return sum(1 for t in tasks if t in st.flags), len(tasks)


def objective(app):
    st = app.state
    fl, day = st.flags, st.story.day
    if day == 0:
        if "thermostat_done" not in fl:
            return "Goal: Adam is freezing - check the thermostat (wall, near the plant)"
        if "couch_done" not in fl:
            return "Goal: decide where the couch goes"
        if "movie_done" not in fl:
            return "Goal: sit on the couch - movie night?"
        return "Explore the apartment. Talk to Adam when you want to call it a night."
    if day == 1:
        if "dishes_done" not in fl:
            return "Goal: the kitchen is a mess - check the sink"
        if "grocery_done" not in fl:
            return "Goal: plan the groceries at the fridge"
        return "Explore a bit more. Talk to Adam to call it a night."
    if "surprise_done" not in fl:
        return "Goal: Adam is hiding something - talk to him"
    if "finale_done" not in fl:
        return "Goal: meet Adam at the dining table"
    return ""
