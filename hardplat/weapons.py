"""Den andre hånda: knokeskudd (venstre mus) og nærkampslag (MB5).

Hanska sitter på den ene hånda og brukes av Rocket Punch. Den lille hånda
skyter hagl rett ut fra knokene (ingen våpen) og kan slå. Dette er ikke
evner (Ability), fordi de ikke tar over bevegelsen: man kan løpe og hoppe
mens man skyter og slår.
"""
import math
import pygame
import config
import sounds
from timer import Cooldown, Timer


class HandAttack:
    """Grunnklassen for angrepene med den andre hånda.

    use() gir NotImplementedError, akkurat som Ability: hvert angrep må lage
    sin egen versjon, men OffHand kan behandle alle angrep likt.
    """

    def __init__(self, owner, cooldown_time):
        self.owner = owner
        self.cooldown = Cooldown(cooldown_time)
        self.active = False     # lyser HUD-ikonet mens angrepet pågår

    def can_use(self):
        return self.cooldown.ready()

    def use(self, world):
        raise NotImplementedError("Hvert angrep må lage sin egen use()")

    def update(self, dt, world):
        self.cooldown.update(dt)

    def draw(self, surface, camera):
        """Standard: ingenting."""

    def hand_pos(self, angle):
        """Der hånda er når den strekkes ut i retningen angle (radianer).

        Den går ut fra midten av kroppen. Først lå den i skulderhøyde, men da
        gikk de øverste haglene over Walker-fiendene, som er lavere enn spilleren.
        """
        rect = self.owner.rect
        reach = rect.width // 2 + 6
        return rect.centerx + math.cos(angle) * reach, rect.centery + math.sin(angle) * reach

    def hit(self, enemy, world, damage, knockback_x, knockback_y):
        """Felles for hagl og slag: gi skade og fyll ult-måleren."""
        dealt = enemy.take_damage(damage, knockback_x, knockback_y)
        self.owner.on_damage_dealt(dealt)
        return dealt


class Pellet:
    """Ett hagl. Flyr rett fram til det treffer noe eller har flydd langt nok."""

    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.old_x = x
        self.old_y = y
        self.vx = math.cos(angle) * config.SHOT_SPEED
        self.vy = math.sin(angle) * config.SHOT_SPEED
        self.distance = 0.0
        self.done = False

    def rect(self, x, y):
        return pygame.Rect(round(x) - 3, round(y) - 3, 6, 6)

    def hit_rect(self):
        """Hele strekningen haglet flyttet seg denne framen.

        Haglet flytter seg ca. 17 px per frame (33 px ved lav FPS). Sjekket vi
        bare der det havnet, kunne det hoppe rett over en smal fiende.
        """
        return self.rect(self.old_x, self.old_y).union(self.rect(self.x, self.y))

    def update(self, dt, level):
        self.old_x = self.x
        self.old_y = self.y
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.distance += config.SHOT_SPEED * dt
        if self.distance >= config.SHOT_RANGE or level.rect_hits_solid(self.rect(self.x, self.y)):
            self.done = True

    def draw(self, surface, camera):
        start = camera.to_screen(self.old_x, self.old_y)
        end = camera.to_screen(self.x, self.y)
        pygame.draw.line(surface, config.GAUNTLET_HOT, start, end, 3)


class KnuckleShot(HandAttack):
    """Skyter mange hagl i en vifte ut fra knokene, som et haglskudd.

    Sterk på kort hold, ingenting langt unna.
    """

    def __init__(self, owner):
        super().__init__(owner, config.SHOT_COOLDOWN)
        self.pellets = []
        self.flash = Timer(config.SHOT_FLASH_TIME)
        self.ammo = config.SHOT_AMMO
        self.reload = Timer(config.SHOT_RELOAD_TIME)
        self.angle = 0.0        # retningen til siste skudd, i radianer

    def can_use(self):
        return super().can_use() and self.ammo > 0

    def aim_angle(self, aim):
        """Vinkelen fra spilleren mot musa. Uten mus: rett fram."""
        if aim is None:
            return 0.0 if self.owner.facing > 0 else math.pi
        return self.owner.angle_to(aim)

    def use(self, world, aim=None):
        self.angle = self.aim_angle(aim)
        # Sikter man bak seg, snur spilleren seg mot musa.
        self.owner.facing = 1 if math.cos(self.angle) >= 0 else -1
        x, y = self.hand_pos(self.angle)
        # Haglene spres jevnt rundt retningen mot musa.
        step = config.SHOT_SPREAD / (config.SHOT_PELLETS - 1)
        for i in range(config.SHOT_PELLETS):
            angle = self.angle - config.SHOT_SPREAD / 2 + i * step
            self.pellets.append(Pellet(x, y, angle))
        self.ammo -= 1
        # Omladingen starter på nytt etter hvert skudd. Skyter man ikke på
        # SHOT_RELOAD_TIME sekunder, er magasinet fullt igjen.
        self.reload.start()
        self.flash.start()
        self.cooldown.start()
        world.effects.shake.start(2, 0.08)
        sounds.play("shot")

    def update(self, dt, world):
        super().update(dt, world)
        self.reload.update(dt)
        if self.reload.done() and self.ammo < config.SHOT_AMMO:
            self.ammo = config.SHOT_AMMO
        self.flash.update(dt)
        self.active = self.flash.active()
        flying = []
        any_hit = False
        for pellet in self.pellets:
            pellet.update(dt, world.level)
            if not pellet.done and self.check_hit(pellet, world):
                any_hit = True
            if not pellet.done:
                flying.append(pellet)
        self.pellets = flying
        # Én treff-lyd per frame, selv om flere hagl treffer samtidig.
        if any_hit:
            sounds.play("shot_hit")

    def check_hit(self, pellet, world):
        """Et hagl treffer bare én fiende, så forsvinner det. Returnerer True ved treff."""
        for enemy in world.living_enemies():
            if pellet.hit_rect().colliderect(enemy.rect):
                direction = 1 if pellet.vx > 0 else -1
                self.hit(enemy, world, config.SHOT_DAMAGE, direction * config.SHOT_KNOCKBACK, 0)
                world.effects.burst(round(pellet.x), round(pellet.y), 3, config.GAUNTLET_HOT, 150)
                pellet.done = True
                return True
        return False

    def draw(self, surface, camera):
        for pellet in self.pellets:
            pellet.draw(surface, camera)
        if self.flash.active():
            self.draw_knuckle_flash(surface, camera)

    def draw_knuckle_flash(self, surface, camera):
        """Den lille knyttneven strekt fram, med et glimt foran knokene.

        Det finnes ingen skyte-sprite, så vi tegner hånda og glimtet selv.
        """
        x, y = camera.to_screen(*self.hand_pos(self.angle))
        flash_x = x + round(math.cos(self.angle) * 10)
        flash_y = y + round(math.sin(self.angle) * 10)
        pygame.draw.circle(surface, config.GAUNTLET_HOT, (flash_x, flash_y), 11)
        pygame.draw.circle(surface, (255, 255, 255), (flash_x, flash_y), 5)
        pygame.draw.circle(surface, config.INK, (x, y), 9)
        pygame.draw.circle(surface, config.HUD_EMPTY, (x, y), 6)


class Melee(HandAttack):
    """Et raskt slag med den andre hånda. Treffer hver fiende én gang per slag."""

    def __init__(self, owner):
        super().__init__(owner, config.MELEE_COOLDOWN)
        self.swing = Timer(config.MELEE_TIME)
        self.already_hit = []

    def use(self, world):
        self.swing.start()
        self.cooldown.start()
        sounds.play("melee")
        self.already_hit = []
        self.hit_enemies(world)

    def hit_box(self):
        width, height = config.MELEE_SIZE
        box = pygame.Rect(0, 0, width, height)
        box.centery = self.owner.rect.centery
        if self.owner.facing > 0:
            box.left = self.owner.rect.centerx
        else:
            box.right = self.owner.rect.centerx
        return box

    def update(self, dt, world):
        super().update(dt, world)
        self.swing.update(dt)
        self.active = self.swing.active()
        if self.active:
            self.hit_enemies(world)

    def hit_enemies(self, world):
        box = self.hit_box()
        for enemy in world.living_enemies():
            # Slaget varer flere frames. Uten lista ville samme fiende blitt truffet hver frame.
            if enemy in self.already_hit or not box.colliderect(enemy.rect):
                continue
            self.already_hit.append(enemy)
            self.hit(enemy, world, config.MELEE_DAMAGE, self.owner.facing * config.MELEE_KNOCKBACK, -150)
            world.effects.burst(box.centerx, box.centery, 6, config.HUD_COLOR, 200)
            world.effects.shake.start(2, 0.08)
            sounds.play("melee_hit")

    def draw(self, surface, camera):
        if not self.swing.active():
            return
        # En bue foran spilleren og en knyttneve som følger buen.
        box = camera.apply(self.hit_box())
        ring = pygame.Rect(0, 0, 76, 76)
        ring.center = (box.left if self.owner.facing > 0 else box.right, box.centery)
        if self.owner.facing > 0:
            start = math.pi / 3 - self.swing.progress() * 2 * math.pi / 3
            pygame.draw.arc(surface, config.HUD_COLOR, ring, start, math.pi / 3, 4)
        else:
            end = 2 * math.pi / 3 + self.swing.progress() * 2 * math.pi / 3
            pygame.draw.arc(surface, config.HUD_COLOR, ring, 2 * math.pi / 3, end, 4)
        fist_x = box.right - 6 if self.owner.facing > 0 else box.left + 6
        pygame.draw.circle(surface, config.INK, (fist_x, box.centery), 9)
        pygame.draw.circle(surface, config.HUD_EMPTY, (fist_x, box.centery), 6)


class OffHand:
    """Den andre hånda. Har knokeskuddet og nærkampslaget.

    Begge bruker samme hånd, så etter et skudd eller slag må den andre vente
    HAND_BUSY_TIME. Player har én OffHand (komposisjon), slik den har evnene.
    """

    def __init__(self, owner):
        self.attacks = {"shot": KnuckleShot(owner), "melee": Melee(owner)}
        self.busy = Timer(config.HAND_BUSY_TIME)

    def update(self, dt, world, controls, free):
        """free: er hånda ledig, altså er spilleren ikke midt i en evne eller truffet?"""
        self.busy.update(dt)
        for attack in self.attacks.values():
            attack.update(dt, world)
        if free and not self.busy.active():
            self.try_attack(world, controls)

    def try_attack(self, world, controls):
        for name in ("shot", "melee"):
            attack = self.attacks[name]
            if controls.get(name + "_pressed") and attack.can_use():
                if name == "shot":
                    attack.use(world, controls.get("aim"))
                else:
                    attack.use(world)
                self.busy.start()
                return

    def draw(self, surface, camera):
        for attack in self.attacks.values():
            attack.draw(surface, camera)
