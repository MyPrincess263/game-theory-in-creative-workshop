"""Memoire narrative : ce qu'Emma a appris, les indices, le journal, les souvenirs.
Volontairement SEPAREE de GameState.stats et des algorithmes de theorie des jeux :
les strategies d'Adam (scenarios/*.py) ne lisent jamais cet objet."""

DAY_NAMES = ("Friday", "Saturday", "Sunday")

FACT_TEXT = {
    "crowds": "Adam doesn't like crowded places.",
    "quiet": "Adam prefers quiet evenings.",
    "movies": "Adam loves movie nights.",
    "budget": "Adam is worried about the grocery budget.",
    "shared": "Adam appreciates shared responsibilities.",
}
CLUE_TEXT = {
    "calendar": "The calendar: Sunday, 7:00 pm, marked with a star. 'Don't ask!' - in Adam's handwriting.",
    "list": "Hidden in the fridge list, below the groceries: candles, 'the good pasta', ribbon.",
    "drawer": "A bundle of old ticket stubs and a cafe napkin, kept carefully in a drawer.",
    "phone": "A message on Adam's phone: 'Did you finish the box yet? Sunday is going to be perfect.'",
    "letter": "A hidden letter. Adam has walked past this building for three years - it's on the street of our first date.",
    "deflect": "Every time I ask about Sunday, Adam changes the subject.",
    "bag": "Adam slipped a small paper bag into the cart and wouldn't let me look inside.",
}
MEMORY_TEXT = {
    "first_date": "The photo: our first date at the cafe on the corner. It rained. I laughed at his umbrella.",
}
# Pour quelle hypothese les indices comptent : "Adam veut une soiree calme a la maison" (Quiet)
# contre "Adam veut sortir" (Social). Valeur = rapport de vraisemblance (Bayes).
LIKELIHOOD = {
    "crowds": 1.8, "quiet": 1.4, "movies": 1.1, "budget": 1.1, "shared": 1.0,
    "calendar": 1.1, "list": 1.8, "drawer": 1.3, "phone": 1.6, "letter": 1.5, "deflect": 1.0, "bag": 1.2,
}


class Story:
    def __init__(self):
        self.day = 0
        self.facts = []        # ce qu'Emma sait d'Adam (ordre de decouverte)
        self.clues = []
        self.memories = []
        self.counters = {}
        self.notes = set()
        self.choices = {}
        self.signals = {}      # indices obtenus en parlant a Adam : id -> rapport de vraisemblance
        self.journal = []      # {"key", "day", "text"}
        self.recent_snoop = 0.0

    # ----- ecriture
    def learn(self, fact):
        if fact not in self.facts:
            self.facts.append(fact)
            return True
        return False

    def clue(self, cid):
        if cid not in self.clues:
            self.clues.append(cid)
            return True
        return False

    def remember(self, mid):
        if mid not in self.memories:
            self.memories.append(mid)

    def count(self, key, n=1):
        self.counters[key] = self.counters.get(key, 0) + n

    def note(self, key):
        self.notes.add(key)

    def choose(self, key, idx):
        self.choices[key] = idx

    def signal(self, key, lr):
        self.signals[key] = lr

    def add_journal(self, key, text, day=None):
        if any(j["key"] == key for j in self.journal):
            return
        self.journal.append({"key": key, "day": self.day if day is None else day, "text": text})

    # ----- lecture
    def knows(self, fact):
        return fact in self.facts

    def has_clue(self, cid):
        return cid in self.clues

    def has(self, key):
        return key in self.notes

    def n(self, key):
        return self.counters.get(key, 0)

    def choice(self, key, default=None):
        return self.choices.get(key, default)

    def belief_quiet(self, prior=0.5):
        """P(Adam veut une soiree calme | ce qu'Emma a observe) : mise a jour de Bayes en cotes."""
        odds = prior / (1.0 - prior)
        for f in self.facts:
            odds *= LIKELIHOOD.get(f, 1.0)
        for c in self.clues:
            odds *= LIKELIHOOD.get(c, 1.0)
        for lr in self.signals.values():
            odds *= lr
        return odds / (1.0 + odds)

    # ----- sauvegarde
    def to_dict(self):
        return {"day": self.day, "facts": list(self.facts), "clues": list(self.clues), "memories": list(self.memories),
                "counters": dict(self.counters), "notes": sorted(self.notes), "choices": dict(self.choices),
                "signals": dict(self.signals), "journal": list(self.journal)}

    @classmethod
    def from_dict(cls, d):
        s = cls()
        d = d or {}
        s.day = int(d.get("day", 0))
        s.facts = list(d.get("facts", []))
        s.clues = list(d.get("clues", []))
        s.memories = list(d.get("memories", []))
        s.counters = dict(d.get("counters", {}))
        s.notes = set(d.get("notes", []))
        s.choices = dict(d.get("choices", {}))
        s.signals = dict(d.get("signals", {}))
        s.journal = list(d.get("journal", []))
        return s
