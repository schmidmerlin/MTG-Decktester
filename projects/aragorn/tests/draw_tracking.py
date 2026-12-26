"""Non-invasive draw provenance instrumentation for the Aragorn adapter."""
from collections import Counter

def install(hero):
    if getattr(hero, "_draw_tracking_installed", False):
        return
    draw, access = hero.draw, hero.access

    def tracked_draw(g, k=1, source=None):
        if hasattr(g, "table"):
            t = g.table
            if not hasattr(g, "_draw_ordinal"):
                g._draw_ordinal = len(g.initial)
                for ordinal, name in enumerate(g.initial, 1):
                    t.note("access_detail", card=name, origin="opening", ordinal=ordinal,
                           source=None, turn=0)
            # The library is drawn from the right. Record actual order, including
            # extra draws, while keeping the source independent of the ordinal.
            for name in list(reversed(g.lib))[:max(0, k)]:
                g._draw_ordinal += 1
                t.note("access_detail", card=name, origin="extra" if source else "normal",
                       ordinal=g._draw_ordinal, source=source, turn=max(1, g.round))
        return draw(g, k, source)

    def tracked_access(g, name, kind="other"):
        if hasattr(g, "table") and kind not in ("draw", "engine"):
            g.table.note("access_detail", card=name, origin=kind, ordinal=None,
                         source=getattr(g, "lastSpell", None), turn=max(1, g.round))
        return access(g, name, kind)

    hero.draw, hero.access = tracked_draw, tracked_access
    hero._draw_tracking_installed = True

def summarize(events):
    first = {}
    for e in events:
        if e["event"] == "access_detail":
            first.setdefault(e["card"], {k: e.get(k) for k in ("origin", "ordinal", "source", "turn")})
    return first
