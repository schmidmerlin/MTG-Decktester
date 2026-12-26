from mana import *
class PilotMana(Mana):
 def safeguard(g):
  # Soft ordering starts at T4. Hand and mana checks run even in earlier combats.
  if g.scan and g.turn<4 and (g.pre or g.combat_done):
   g.reserve_hand()
  else:super().safeguard()
