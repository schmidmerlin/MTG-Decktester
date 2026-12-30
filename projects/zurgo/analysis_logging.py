"""Optional, observational card analysis for the Zurgo sideboard pilot.

The normal pilot remains unchanged. No library order or future draws are logged.
"""
def plain(value):
    """Keep event payloads serializable without retaining mutable game objects."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [plain(v) for v in value]
    return {"uid": getattr(value, "uid", None), "type": type(value).__name__}


class AnalysisLog:
    """One game, including compact context before the first trigger."""
    def __init__(self, cards, trigger_event=None):
        self.cards = set(cards)
        self.trigger_event = trigger_event
        self.triggered = False
        self.trigger = None
        self.rows = []
        self.sequence = 0

    def record(self, event, payload, *, rnd, turn, active, phase, piece_names=None):
        self.sequence += 1
        names = piece_names or {}
        payload = plain(payload)
        # Attach names while piece identifiers still refer to the same objects.
        for field in ('id', 'source', 'target', 'token'):
            value = payload.get(field)
            if isinstance(value, int) and value in names:
                payload[field + '_name'] = names[value]
        card = payload.get('card')
        card_name = card.rsplit('#', 1)[0] if isinstance(card, str) else None
        selected_access = event in ('access', 'cast') and card_name in self.cards
        if not self.triggered and (selected_access or
                (self.trigger_event is not None and event == self.trigger_event)):
            self.triggered = True
            self.trigger = {'event': event, 'seq': self.sequence, 'card': card_name}
        context = {'access', 'cast', 'land', 'attack', 'blocks', 'damage', 'loss',
                   'mana', 'answer', 'opponent_spell', 'trigger_resolved',
                   'zurgo_trigger', 'analysis_main_choice', 'analysis_cast_choice',
                   'analysis_sacrifice_choice', 'analysis_sacrifice_result'}
        if self.triggered or event in context or card_name in self.cards:
            self.rows.append(dict(seq=self.sequence, round=rnd, turn=turn,
                                  active=active, phase=phase,
                                  detail='full' if self.triggered else 'context',
                                  event=event, data=payload))

    def export(self):
        return dict(triggered=self.triggered, trigger=self.trigger, events=self.rows)


class AnalysisPilot:
    """Mixin placed before SideboardB3 or SideboardB4 in the MRO."""
    def __init__(self, *args, analysis_cards=(), trigger_event=None, **kwargs):
        self.analysis_log = AnalysisLog(analysis_cards, trigger_event)
        self.analysis_names = {}
        super().__init__(*args, **kwargs)

    def analysis_pieces(self):
        return {x.uid: self.name(x) for p in self.players for x in p.board
                if self.name(x)}

    def analysis_snapshot(self):
        # Only public board and the pilot's own hand/resources. Never library order.
        p = self.players[0]
        board = []
        for seat, player in enumerate(self.players):
            for x in player.board:
                board.append(dict(uid=x.uid, name=self.name(x) or x.kind, owner=seat,
                    kind=x.kind, tapped=x.tapped, token=x.token, power=x.power,
                    toughness=x.tough, attacking=x.uid in self.attacking,
                    phased=x.phased))
        return dict(hand=list(self.hand), mana=p.mana, life=p.life,
                    floating=list(self.floating), board=board,
                    opponent_life=[q.life for q in self.players[1:] if q.alive])

    def analysis_record(self, event, **payload):
        players = getattr(self, 'players', ())
        turn = players[0].turns if players else None
        names = dict(self.analysis_names)
        if hasattr(self, 'ids') and players:
            names.update(self.analysis_pieces())
        self.analysis_log.record(event, payload, rnd=getattr(self, 'round', 0),
            turn=turn, active=getattr(self, 'active', None),
            phase=getattr(self, 'phase', 'setup'), piece_names=names)

    def note(self, event, **kw):
        if event == 'trigger_resolved':
            self.analysis_record('analysis_trigger_order', selected=kw.get('ability'),
                remaining=[dict(label=t.label, controller=t.controller) for t in self.pending],
                rule='pilot APNAP order; selected trigger already popped',
                context=self.analysis_snapshot())
        elif event == 'attack' and kw.get('player') == 0:
            self.analysis_record('analysis_attack_choice', assignments=kw.get('assignments'),
                context=self.analysis_snapshot(),
                rule='declared attackers; alternative attacks not enumerated')
        self.analysis_record(event, **kw)
        return super().note(event, **kw)

    def observe_main_choice(self, options, selected):
        # The pilot chooses max(score, key, face, x); these are its actual options.
        def describe(o):
            score, key, face, x = o
            return dict(card=key, score=score, face=face, x=x)
        self.analysis_record('analysis_main_choice',
            selected=describe(selected) if selected else None,
            options=[describe(o) for o in options],
            rule='maximum pilot score, then tuple tie-break',
            context=self.analysis_snapshot())

    def cast_action(self, key, **kwargs):
        self.analysis_record('analysis_cast_choice', card=key,
            arguments=kwargs, context=self.analysis_snapshot())
        return super().cast_action(key, **kwargs)

    def sacrifice(self, outlet, victim, color='B'):
        self.analysis_record('analysis_sacrifice_choice',
            outlet=self.name(outlet), victim=self.name(victim), victim_id=victim.uid,
            attacking=victim.uid in self.attacking, color=color,
            context=self.analysis_snapshot())
        result = super().sacrifice(outlet, victim, color=color)
        self.analysis_record('analysis_sacrifice_result', success=result)
        return result

    def treasure(self):
        made = super().treasure()
        self.analysis_record('analysis_treasure_created', count=len(made),
                             ids=[x.uid for x in made])
        return made

    def token(self, *args, **kwargs):
        made = super().token(*args, **kwargs)
        self.analysis_record('analysis_tokens_created',
            tokens=[dict(uid=x.uid, name=self.name(x)) for x in made])
        return made

    def remove_many(self, events):
        events = list(events)
        for x, *_ in events:
            name = self.name(x)
            if name:
                self.analysis_names[x.uid] = name
        return super().remove_many(events)
