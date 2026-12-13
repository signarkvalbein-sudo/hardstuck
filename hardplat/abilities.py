"""Evnene til spilleren. Ability er grunnklassen, og hver evne er en egen klasse."""
import math
import pygame
import config
import sounds
from timer import Cooldown, Timer


def blend(low, high, fraction):
    """Et tall mellom low og high. fraction 0 gir low, 1 gir high."""
    return low + (high - low) * fraction


class Ability:
    """Grunnklassen for alle evner.

    start() og update() gir NotImplementedError her. Det betyr at Ability er
    en «abstrakt» klasse: den beskriver hva en evne kan, men hver evne må
    lage sin egen versjon av start() og update(). Player kan da behandle alle
    evner likt (ability.update(...)) uten å vite hvilken evne det er.
    """

    def __init__(self, owner, cooldown_time):
        self.owner = owner
        self.cooldown = Cooldown(cooldown_time)
        self.active = False
        self.gravity = True     # bruker eieren tyngdekraft mens evnen er aktiv?
        # Kan en annen evne starte midt i denne? (Meteor Strike sier nei.)
        self.can_be_interrupted = True

    def can_use(self):
        return self.cooldown.ready() and not self.active

    def start(self):
        raise NotImplementedError("Hver evne må lage sin egen start()")

    def update(self, dt, world, controls):
        raise NotImplementedError("Hver evne må lage sin egen update()")

    def after_move(self, world):
        """Kalles etter at eieren har flyttet seg denne framen. Standard: ingenting."""

    def modify_damage(self, amount, knockback_x):
        """Lar en evne endre skaden eieren tar. Standard: ingen endring."""
        return amount

    def focus_rect(self):
        """Det kameraet skal følge mens evnen er aktiv. Standard: spilleren."""
        return self.owner.rect

    def end(self):
        self.active = False
        self.gravity = True
        self.cooldown.start()
        self.owner.ability_ended()

    def draw(self, surface, camera):
        """Det evnen tegner i tillegg til spilleren. Standard: ingenting."""


class RocketPunch(Ability):
    """Hold for å lade, slipp for å kaste deg fremover med hanska."""

    def __init__(self, owner):
        super().__init__(owner, config.PUNCH_COOLDOWN)
        self.phase = ""
        self.charge_time = 0.0
        self.distance = 0.0
        self.damage = 0.0
        self.knockback = 0.0
        self.start_x = 0.0
        self.recover_timer = Timer(config.PUNCH_END_TIME)

    def start(self):
        self.phase = "charge"
        self.charge_time = 0.0
        self.owner.set_state("charge")

    def charge_fraction(self):
        return min(self.charge_time / config.PUNCH_MAX_CHARGE, 1.0)

    def aim_time_left(self):
        """Hvor lenge man kan holde til før slaget går av av seg selv."""
        return config.PUNCH_MAX_CHARGE + config.PUNCH_AIM_TIME - self.charge_time

    def update(self, dt, world, controls):
        owner = self.owner
        if self.phase == "charge":
            self.update_charge(dt, controls)
        elif self.phase == "dash":
            owner.vx = owner.facing * config.PUNCH_SPEED
            owner.vy = 0
        elif self.phase == "recover":
            owner.vx *= 0.8
            self.recover_timer.update(dt)
            if self.recover_timer.done():
                self.end()

    def update_charge(self, dt, controls):
        was_full = self.charge_fraction() >= 1
        self.charge_time += dt
        if not was_full and self.charge_fraction() >= 1:
            sounds.play("charge_full")
        # Man kan gå sakte og hoppe mens man lader. Da står man ikke helt stille
        # og blir et lett mål, men kan heller ikke løpe fra alt med et ladet slag.
        # run() snur også spilleren, så man kan sikte.
        self.owner.run(controls)
        self.owner.vx *= config.PUNCH_CHARGE_MOVE
        self.owner.handle_jump(dt, controls)
        # Etter full lading blir slaget ikke sterkere, men man kan holde i
        # PUNCH_AIM_TIME sekunder til for å sikte. Så går det av av seg selv.
        if not controls.get("punch_held") or self.aim_time_left() <= 0:
            self.launch()

    def launch(self):
        """Regner ut lengde og skade fra hvor lenge vi ladet, og starter dashet."""
        fraction = self.charge_fraction()
        self.distance = blend(config.PUNCH_MIN_DIST, config.PUNCH_MAX_DIST, fraction)
        self.damage = blend(config.PUNCH_MIN_DAMAGE, config.PUNCH_MAX_DAMAGE, fraction)
        self.knockback = blend(config.PUNCH_MIN_KNOCKBACK, config.PUNCH_MAX_KNOCKBACK, fraction)
        if self.owner.empowered:
            self.distance *= config.EMPOWER_MULT
            self.damage *= config.EMPOWER_MULT
            self.owner.empowered = False
        self.start_x = self.owner.x
        self.phase = "dash"
        self.gravity = False
        self.owner.vy = 0
        self.owner.vx = self.owner.facing * config.PUNCH_SPEED
        self.owner.set_state("punch")

    def after_move(self, world):
        if self.phase != "dash":
            return
        target = self.find_target(world)
        if target is not None:
            self.hit(target, world)
            self.finish_dash()
        elif self.owner.hit_wall or abs(self.owner.x - self.start_x) >= self.distance:
            self.finish_dash()

    def fist_rect(self):
        """Hitboksen til hanska: litt foran spilleren."""
        fist = self.owner.rect.inflate(0, -20)
        fist.width = 24
        if self.owner.facing > 0:
            fist.left = self.owner.rect.right - 4
        else:
            fist.right = self.owner.rect.left + 4
        return fist

    def find_target(self, world):
        fist = self.fist_rect()
        for enemy in world.living_enemies():
            if fist.colliderect(enemy.rect):
                return enemy
        return None

    def hit(self, enemy, world):
        dealt = enemy.take_damage(self.damage, self.owner.facing * self.knockback, -250)
        self.owner.on_damage_dealt(dealt)
        sounds.play("hit")
        world.hit_stop.start(config.HIT_STOP)
        world.effects.burst(self.fist_rect().centerx, self.fist_rect().centery, 10, config.GAUNTLET_HOT)
        world.effects.shake.start(3, 0.1)

    def finish_dash(self):
        self.phase = "recover"
        self.gravity = True
        self.owner.vx = self.owner.facing * 200
        self.recover_timer.start()
        self.owner.set_state("punch_end")

    def draw(self, surface, camera):
        if self.phase != "charge":
            return
        # Ladering: en bue rundt spilleren som blir hel når slaget er fulladet.
        x, y = camera.to_screen(self.owner.rect.centerx, self.owner.rect.centery)
        ring = pygame.Rect(0, 0, 84, 84)
        ring.center = (x, y)
        angle = self.charge_fraction() * 2 * math.pi
        pygame.draw.circle(surface, config.INK, (x, y), 44, 2)
        if angle > 0.05:
            pygame.draw.arc(surface, config.GAUNTLET, ring, math.pi / 2, math.pi / 2 + angle, 5)
        if self.charge_fraction() >= 1:
            # Fulladet: en ytre bue som krymper viser hvor lenge man kan sikte til.
            left = min(self.aim_time_left() / config.PUNCH_AIM_TIME, 1.0)
            outer = ring.inflate(16, 16)
            pygame.draw.arc(surface, config.GAUNTLET_HOT, outer, math.pi / 2, math.pi / 2 + left * 2 * math.pi, 2)


class PowerBlock(Ability):
    """Trykk E for å holde opp et skjold, trykk igjen for å ta det ned.

    Treff forfra tar bare litt skade. Først måtte man holde E inne, nå er det
    en av/på-knapp (toggle). Skjoldet går fortsatt ned av seg selv etter
    BLOCK_MAX_TIME, ellers kunne man stått bak det for alltid.
    """

    def __init__(self, owner):
        super().__init__(owner, config.BLOCK_COOLDOWN)
        self.timer = Timer(config.BLOCK_MAX_TIME)
        self.blocked_total = 0.0

    def start(self):
        self.timer.start()
        self.owner.set_state("block")
        sounds.play("block_start")

    def update(self, dt, world, controls):
        self.timer.update(dt)
        self.owner.vx = 0
        # Startet vi med et trykk på E, er block_pressed bare sann den første
        # framen. Et nytt trykk senere betyr derfor «slå av».
        if controls.get("block_pressed") or self.timer.done():
            self.end()

    def from_front(self, knockback_x):
        """Kommer treffet forfra? Tilbakeslaget dytter oss bort fra den som slo,
        så kommer slaget forfra, peker tilbakeslaget motsatt vei av facing."""
        return knockback_x * self.owner.facing < 0

    def modify_damage(self, amount, knockback_x):
        if not self.from_front(knockback_x):
            return amount
        taken = amount * config.BLOCK_FACTOR
        self.add_blocked(amount - taken)
        return taken

    def add_blocked(self, amount):
        """Blokkert skade lades opp til en Empowered Rocket Punch."""
        self.blocked_total += amount
        if self.blocked_total >= config.EMPOWER_NEEDED:
            self.owner.empowered = True
            self.blocked_total = 0.0
            sounds.play("empowered")

    def draw(self, surface, camera):
        rect = camera.apply(self.owner.rect)
        # Gjennomsiktig skjold: tegnes på en egen flate med alfa.
        shield = pygame.Surface((40, 76), pygame.SRCALPHA)
        pygame.draw.ellipse(shield, config.SHIELD + (90,), shield.get_rect())
        pygame.draw.ellipse(shield, config.SHIELD + (220,), shield.get_rect(), 3)
        x = rect.right - 8 if self.owner.facing > 0 else rect.left - 32
        surface.blit(shield, (x, rect.centery - 38))
        # Liten måler over hodet: hvor nær vi er Empowered.
        fill = self.blocked_total / config.EMPOWER_NEEDED
        pygame.draw.rect(surface, config.INK, (rect.centerx - 22, rect.top - 18, 44, 8))
        pygame.draw.rect(surface, config.EMPOWER_COLOR, (rect.centerx - 20, rect.top - 16, round(40 * fill), 4))
