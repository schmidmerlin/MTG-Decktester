"""Compare current upkeep policy with a turn-three commander priority."""
from .testboard_pilot import TestboardPilot
from .rules import COMMANDER

class CommanderFirstRemora(TestboardPilot):
    def keep_remora(self, age):
        if age >= 2 and self.command and self.payment(COMMANDER, 2*self.command_casts) is not None:
            self.note("remora_commander_priority", age=age)
            return False
        return super().keep_remora(age)
