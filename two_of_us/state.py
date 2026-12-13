CHARS = ("emma", "adam")
STATS = ("love", "trust", "mood")


from story import Story


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (set, frozenset)):
        return sorted(_jsonable(v) for v in o)
    return o


class GameState:
    def __init__(self):
        self.stats = {c: {"love": 60.0, "trust": 50.0, "mood": 60.0} for c in CHARS}
        self.flags = set()
        self.unlocked = {"living_room"}
        self.history = []     # liste des decisions (servira pour les jeux repetes)
        self.outcomes = {}    # resultat de chaque scenario
        self._events = []
        self.story = Story()   # memoire narrative (separee des stats et de la theorie des jeux)

    def to_dict(self):
        return {"stats": self.stats, "flags": sorted(self.flags), "unlocked": sorted(self.unlocked),
                "history": _jsonable(self.history), "outcomes": _jsonable(self.outcomes), "story": self.story.to_dict()}

    def load_dict(self, d):
        for c in CHARS:
            self.stats[c].update(d.get("stats", {}).get(c, {}))
        self.flags = set(d.get("flags", []))
        self.unlocked = set(d.get("unlocked", [])) | {"living_room"}
        self.history = list(d.get("history", []))
        self.outcomes = dict(d.get("outcomes", {}))
        self.story = Story.from_dict(d.get("story"))

    def change(self, who, stat, delta):
        if who == "both":
            for c in CHARS:
                self.change(c, stat, delta)
            return
        old = self.stats[who][stat]
        new = max(0.0, min(100.0, old + delta))
        self.stats[who][stat] = new
        if new != old:
            self._events.append((who, stat, new - old))

    def pop_events(self):
        ev, self._events = self._events, []
        return ev

    def mood_tier(self, who):
        m = self.stats[who]["mood"]
        return "low" if m < 35 else ("high" if m > 75 else "mid")
