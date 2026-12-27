"""Card metadata absent from the legacy card cache. Rules are in testboard_pilot."""
import common

EXTRA = {
    "King T'Challa": ("{1}{W}{U}", "Legendary Creature — Human Noble Hero", 3, 2, "WU"),
    "Aragorn and Arwen, Wed": ("{4}{G}{W}", "Legendary Creature — Human Elf Noble", 3, 6, "GW"),
    "Chaos Warp": ("{2}{R}", "Instant", 0, 0, "R"),
    "Tamiyo's Safekeeping": ("{G}", "Instant", 0, 0, "G"),
}
for name,(cost,typ,p,t,colors) in EXTRA.items():
    common.cards[name] = dict(name=name, mana_cost=cost, type_line=typ, power=str(p),
                              toughness=str(t), colors=list(colors), color_identity=list(colors),
                              cmc=sum(int(c) if c.isdigit() else 1 for c in __import__('re').findall(r'\{([^}]+)\}',cost)),
                              oracle_text=("Vigilance" if name=="Aragorn and Arwen, Wed" else ""))
