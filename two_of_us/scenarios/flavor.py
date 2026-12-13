"""Petites repliques quand on interagit avec les objets (hors scenarios)."""
from scenarios.commands import Say


def lines_for(app, oid, n):
    st = app.state
    adam_low = st.stats["adam"]["mood"] < 40
    couch = st.outcomes.get("couch", {}).get("final")
    dish = st.outcomes.get("dishes", {})
    helped = dish.get("helped", 0)
    T = {
        "tv": [[("emma", "It's a very nice TV. For a very small living room.", "neutral")],
               [("adam", "Don't touch the cables. They're organized. In a way only I understand.", "happy")],
               [("emma", "It's off, and it's still the loudest object in the room.", "neutral")]],
        "window": [[("emma", "Look at that light. We live here now. Still weird to say.", "happy")],
                   [("adam", "right, great view. Of a man across the street eating cereal.", "neutral")]],
        "bookshelf": [[("emma", "Your books and mine, mixed together. It's basically a marriage certificate.", "happy")],
                      [("adam", "We own four cookbooks and zero recipes we've actually cooked.", "neutral")]],
        "plant": [[("emma", "He's called Gerald. He's already judging our living room.", "happy")],
                  [("adam", "Is it supposed to lean like that? Gerald seems tired.", "surprised")]],
        "boxes": [[("emma", "Boxes marked 'misc'. The most dangerous label in the world.", "neutral")],
                  [("adam", "I found the box with the cables. And 14 more cables.", "happy")]],
        "thermostat": [[("emma", "18 degrees. Perfectly reasonable.", "neutral"),
                        ("adam", "Or a bonfire. Depends who you ask.", "neutral"),
                        ("narrator", "Something tells you this thermostat will matter later.", "neutral")]],
        "door": [[("narrator", "The kitchen door is blocked by a box. Sort out the couch first. Priorities.", "neutral")]],
        "fridge": [[("adam", "Leftovers! Tomorrow's lunch is solved.", "happy")],
                   [("emma", "Why do we own three kinds of mustard and no vegetables?", "neutral")]],
        "stove": [[("emma", "Our first stove. Please let it be easy to clean.", "neutral")],
                  [("adam", "I can make exactly two meals on it. Pasta, and also pasta.", "happy")]],
        "table": [[("emma", "Our first dinner at our own table. Crumbs included.", "happy")],
                  [("adam", "This table has a wobble. I'm calling it 'character'.", "neutral")]],
    }
    if oid == "couch":
        if couch == "tv":
            T["couch"] = [[("adam", "Best seat in the house. Facing the TV, as the ancient prophecy said.", "happy")]]
        elif couch == "window":
            T["couch"] = [[("emma", "Sunbathing on the couch. I could live here.", "happy")]]
        else:
            T["couch"] = [[("adam", "Comfy. Don't talk to me about the angle.", "neutral")]] if adam_low else \
                         [[("emma", "It's diagonal. It's modern. It's fine.", "neutral")]]
    if oid == "sink":
        if not dish:
            T["sink"] = [[("adam", "We'll deal with the dishes tomorrow. Probably.", "blush")]]
        elif helped <= 1:
            T["sink"] = [[("emma", "It looks... lived in. Very lived in.", "surprised")]]
        else:
            T["sink"] = [[("emma", "A clean sink. We should do this more often.", "happy")]]
    seq = T.get(oid, [[("emma", "Nothing special here.", "neutral")]])
    chosen = seq[n % len(seq)]
    return [Say(s, t, e) for s, t, e in chosen]


def lines_to_gen(ctx, oid):
    n = ctx.flav.get(oid, 0)
    ctx.flav[oid] = n + 1
    yield from lines_for(ctx, oid, n)
