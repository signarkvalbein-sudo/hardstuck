"""World: samler det evnene trenger å vite om spillverdenen.

Evnene må kjenne banen (vegger), fiendene (hvem kan treffes), effektene og
kunne be om hit-stop. Uten World måtte update() tatt fire-fem parametre som
ble sendt videre gjennom Player og inn i hver evne.
"""
from effects import Effects
from timer import Timer


class World:
    def __init__(self, level, enemies=None):
        self.level = level
        if enemies is None:
            enemies = []
        self.enemies = enemies
        self.effects = Effects()
        # Hit-stop: hele spillet fryser et lite øyeblikk når et tungt slag treffer.
        self.hit_stop = Timer(0)

    def living_enemies(self):
        alive = []
        for enemy in self.enemies:
            if not enemy.dead:
                alive.append(enemy)
        return alive
