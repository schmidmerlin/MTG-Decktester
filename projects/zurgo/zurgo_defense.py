"""Defensive policy used only when facing the Zurgo deck."""


class ZurgoDefenseRules:
    def after_blocks(self, attacker, attacks, blocks):
        """Zurgo-only defensive adjustment after the shared block proposal."""
        parent = getattr(super(), 'after_blocks', None)
        if parent:
            parent(attacker, attacks, blocks)
        if attacker != 0 or not self.has_card('Zurgo Stormrender'):
            return
        # A visible outlet can already turn an unblocked attacker into a draw.
        outlets = ("Goblin Bombardment", "Ashnod's Altar", 'Phyrexian Altar',
                   'Viscera Seer', 'Warren Soultrader', 'Yawgmoth, Thran Physician',
                   'Carrion Feeder')
        if any(self.has_card(name) for name in outlets):
            return
        for token, defender in attacks:
            assigned = blocks.get(token.uid, [])
            if not token.token or not assigned or 'indestructible' in token.traits:
                continue
            if getattr(token, 'shield', '') == 'indestructible':
                continue
            # Only decline a block if the proposed blockers can kill the token.
            lethal_damage = sum(max(0, b.power) for b in assigned)
            deathtouch = any('deathtouch' in b.traits and b.power > 0 for b in assigned)
            if lethal_damage < max(1, token.tough - token.damage) and not deathtouch:
                continue
            trial = dict(blocks)
            trial.pop(token.uid, None)
            group = [a for a, d in attacks if d == defender]
            if self.projected_kill(defender, group, trial):
                continue
            blocks.pop(token.uid, None)
            self.note('zurgo_draw_denial', defender=defender, attacker=token.uid,
                      declined_blockers=[b.uid for b in assigned])

