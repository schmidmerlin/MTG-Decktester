"""Aragorn-specific action preferences for shared card rules."""
import sim
GAL='Galadriel, Light of Valinor'
SEL='Selvala, Heart of the Wilds'
class AragornPolicy06:
 def galadriel_mode(g, used): return galadriel_mode(g, used)
 def galadriel_bottom(g, card): return galadriel_bottom(g, card)
 def selvala_haste_target(g, options): return selvala_haste_target(g, options)
 def use_selvala_mana(g, amount): return use_selvala_mana(g, amount)
 def selvala_colors(g): return selvala_colors(g)
 def priority(g,n):
  if n==SEL:return 10 if g.turn<=4 else 7
  if n==GAL:return 9 if any(sim.iscre(x) for x in g.hand if x!=n) else 5
  return super().priority(n)
 def mainphase(g):
  super().mainphase()
  if g.combat_done and g.has('Lightning Greaves'):
   targets=g.creatures()
   if targets:
    x=max(targets,key=lambda q:(q['n'] in (GAL,SEL,'Kyler, Sigardian Emissary','Jetmir, Nexus of Revels','Chulane, Teller of Tales','Enduring Vitality'),g.effective_power(q)))
    g.greaves_id=x['id']
    if hasattr(g,'table'):g.table.note('greaves_protect',card=x['n'])
 def combat(g):
  if g.has('Lightning Greaves') and not g.haste():
   opts=[q for q in g.creatures() if not q['tap'] and not g.ready(q)]
   if opts:
    x=max(opts,key=lambda q:(q['n']==sim.cmd,g.effective_power(q)))
    g.greaves_id=x['id'];g.table.note('greaves_haste',card=x['n'])
  super().combat()


"""Aragorn-specific choices for shared card rules."""
def choose(game, cards):
    import sim
    return max(sorted(cards), key=lambda n: (game.priority(n), -sim.mv(n)), default=None)


def gamble_candidates(game):
    """Aragorn prefers nonlands after reaching four lands."""
    import sim
    return [n for n in game.lib if not sim.landopt(n) or
            sum(p["land"] for p in game.board) < 4]


def choose_sacrifice(game, options):
    """Prefer untapped, expendable permanents for additional costs."""
    import sim
    return min(options, key=lambda p: (
        p["tap"], game.effective_power(p) if p["cre"] else 0))

def choose_x(game, name):
    for amount in range(6, -1, -1):
        if game.payment(name, amount):
            return amount
    return 0


def blink_target(game):
    useful = {'Loran of the Third Path', 'Spellseeker', 'Eternal Witness',
              'Imperial Recruiter', 'Recruiter of the Guard', 'Ranger-Captain of Eos',
              'Aragorn and Arwen, Wed'}
    choices = [p for p in game.board if not p['land'] and not p['token']
               and p['n'] in useful and p['n'] != 'Displacer Kitten']
    return max(choices, key=lambda p: game.priority(p['n']), default=None)


def combined_priority(game, name):
    from top_spell_tutor_rules import TUTORS, green_creature
    if name == "Seedborn Muse":
        return 9 if len(game.board) >= 3 else 6
    if name == "Survival of the Fittest":
        return 8 if sum(sim.iscre(x) for x in game.hand) >= 2 else 4
    if name in ("Farewell", "Cyclonic Rift"):
        return 8 if any(p.alive for p in game.table.players[1:]) else -100
    if name in TUTORS:
        if name == "Natural Order" and not any(green_creature(p) for p in game.creatures()):
            return -100
        if name == "Crop Rotation" and not any(p["land"] for p in game.board):
            return -100
        return 7
    return None


def expanded_priority(game, name):
    if name in {"Field of the Dead", "Glacial Chasm", "The Tabernacle at Pendrell Vale"}:
        return -100
    if name in {"Grim Monolith", "Mana Vault"}:
        return 10 if game.turn <= 4 else 6
    if name in {"Intuition", "Gifts Ungiven", "Jeska's Will"}:
        return 7 if name != "Jeska's Will" or game.turn >= 3 else 4
    if name in {"Humility", "Smothering Tithe", "Rhystic Study", "Underworld Breach",
                "Grand Arbiter Augustin IV", "Displacer Kitten", "Narset, Parter of Veils"}:
        return 4 if name == "Humility" else 8
    if name == "Sylvan Primordial":
        return 7 if any(game.table.players[i].board for i in range(1, 4)) else 3
    if name == "Thassa's Oracle":
        return 10 if len(game.lib) <= 2 else 3
    if name == "Lion's Eye Diamond":
        return 5 if len(game.hand) <= 2 or game.has("Underworld Breach") else -100
    return None


def spell_priority(game, name):
    if name == 'Reconnaissance':
        if game.has('Reconnaissance'): return -100
        ready = sum(not p['tap'] and bool(game.ready(p) or p.get('haste'))
                    for p in game.creatures())
        if not game.combat_done and ready >= 1: return 8
        return 5 if game.has('Aragorn, the Uniter') or len(game.creatures()) >= 2 else 3
    if name == 'Elvish Spirit Guide':
        return -100
    if name == 'Chord of Calling':
        return 8
    if name == 'Silence':
        return 8 if game.turn >= 2 and len(game.hand) >= 2 else -10
    if name == 'Mystic Remora':
        return 9 if game.turn <= 4 else 5
    return None

def farewell_modes(game, pieces):
    table = game.table
    modes = []
    for typ in ("artifact", "creature", "enchantment"):
        targets = [x for x in pieces if typ in x.card_types]
        gain = sum((1 if table.owner(x) else -1) * max(1, table.value(x)) for x in targets)
        if gain >= 3:
            modes.append(typ)
    return modes or ["creature"]


def rift_target(table, targets):
    return max(targets, key=table.value) if targets else None

def meddling_name(game):
    profiles = [s.archetype for s in game.table.players[1:] if s.alive]
    if 'board' in profiles:
        return 'Aurelia, the Warleader'
    if 'control' not in profiles:
        return 'Swords to Plowshares'
    return "Y'shtola, Night's Blessed"


def bodyguard_target(game, options):
    return max(options, key=lambda q: 0 if q['token'] else game.priority(q['n']), default=None)


def protect_permanent(game, permanent):
    return not permanent['token'] and (
        game.priority(permanent['n']) >= 4 or permanent['n'] == 'Aragorn, the Uniter')


def activate_faerie(game):
    return (len(game.lib) > game.buffer() + 10
            and getattr(game, '_faerie_activation', None) != game.turn
            and len(game.hand) < 3
            and sum(game.table.players[i].alive for i in range(1, 4)) <= 2)

# Decisions for the shared legacy card handlers.
def galadriel_mode(game, used):
    options = ['draw', 'mana', 'counters'] if len(game.hand) < 3 else ['mana', 'draw', 'counters']
    return next((mode for mode in options if mode not in used), None)


def galadriel_bottom(game, card):
    return sim.landopt(card) and sum(p['land'] for p in game.board) >= 4


def selvala_haste_target(game, options):
    return options[0] if options and game.hand else None


def use_selvala_mana(game, amount):
    return amount >= 2 and len(game.pool) < 5 and bool(game.hand)


def selvala_colors(game):
    from collections import Counter
    needs = Counter(c for n in game.hand for c in sim.spellcols(n))
    return sorted('WURG', key=lambda c: -needs[c])

# Choices used by the expanded testboard pilot.
def testboard_priority(game, name):
    king = "King T'Challa"
    arwen = "Aragorn and Arwen, Wed"
    eowyn = "Éowyn, Shieldmaiden"
    if name == king: return 9 if game.turn <= 5 else 7
    if name == arwen: return 8 if len(game.creatures()) >= 3 else 3
    if name == eowyn: return 9 if len(game.humans()) >= 2 else 6
    if name in ('Skullclamp', 'Lightning Greaves'): return 8 if game.creatures() else 3
    if name in ('March of Otherworldly Light', 'Get Lost', 'Generous Gift', 'Beast Within',
                'Chaos Warp', 'Resculpt', "Dovin's Veto", 'Flusterstorm', "An Offer You Can't Refuse",
                "Teferi's Protection", 'Heroic Intervention', 'Veil of Summer',
                "Tamiyo's Safekeeping", 'Boros Charm'):
        return -100
    return None


def transform_king(game):
    return len(game.hand) <= 3


def testboard_greaves(game, options):
    return max(options, key=lambda p: (p['n'] == sim.cmd, not game.ready(p),
                                       game.effective_power(p)), default=None)


def testboard_defense(options):
    order = ("Dovin's Veto", 'Flusterstorm', "An Offer You Can't Refuse",
             'Heroic Intervention', 'Boros Charm', "Tamiyo's Safekeeping", 'Veil of Summer')
    return next((n for n in order if n in options), None)


def testboard_spot(options):
    return min(options, key=lambda entry: len(entry[1][1]))


def testboard_counters(line):
    choices = ["Dovin's Veto", "An Offer You Can't Refuse"] if line not in ('commander','tap','ability') else []
    if line in ('spell','grave','reanimate','free'): choices.append('Flusterstorm')
    return choices

def counter_fallback(line, defending_combo):
    choices = ['Arcane Denial', 'Sink into Stupor'] if defending_combo else ['Sink into Stupor']
    if line in ('spell', 'grave', 'reanimate'):
        choices.insert(0, 'Swan Song')
    if defending_combo and line in ('spell', 'grave', 'reanimate', 'artifact', 'commander'):
        choices.insert(0, 'Fierce Guardianship')
    return choices
