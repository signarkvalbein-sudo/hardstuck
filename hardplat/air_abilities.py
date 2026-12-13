"""Meteor Strike og damage_in_radius(), som også Seismic Slam (slam.py) bruker."""
import math
import pygame
import config
import sounds
from abilities import Ability, blend
from effects import Shockwave
from timer import Timer


def distance_to_rect(x, y, rect):
    """Avstand fra et punkt til nærmeste punkt på et rektangel.

    Vi måler til nærmeste kant i stedet for midten, ellers ville store fiender
    (som bossen) vært vanskelige å treffe, siden midten deres er langt unna bakken.
    """
    nearest_x = max(rect.left, min(x, rect.right))
    nearest_y = max(rect.top, min(y, rect.bottom))
    return math.hypot(x - nearest_x, y - nearest_y)


def damage_in_radius(world, x, y, radius, max_damage, min_damage, push, lift):
    """Skader alle fiender innenfor radius fra (x, y). Returnerer total skade.

    Skaden går fra max_damage i midten til min_damage i kanten. Fiendene
    dyttes bort fra midten (push) og løftes opp (lift).
    Både Seismic Slam og Meteor Strike bruker denne (se notater/uke-6.md).
    """
    total = 0
    for enemy in world.living_enemies():
        distance = distance_to_rect(x, y, enemy.rect)
        if distance > radius:
            continue
        damage = blend(max_damage, min_damage, distance / radius)
        direction = 1
        if enemy.rect.centerx < x:
            direction = -1
        total += enemy.take_damage(damage, direction * push, lift)
    return total


class MeteorStrike(Ability):
    """Superevnen: stig ut av skjermen, sikt med A/D og fall ned med et smell."""

    def __init__(self, owner):
        super().__init__(owner, 0.5)
        # Midt i Meteor er man oppe utenfor skjermen og har brukt opp måleren,
        # så en annen evne skal ikke kunne avbryte den.
        self.can_be_interrupted = False
        self.phase = ""
        self.timer = Timer(0)
        self.target_x = 0
        self.target_y = 0
        self.start_bottom = 0

    def can_use(self):
        return super().can_use() and self.owner.ult_charge >= config.ULT_MAX

    def start(self):
        self.owner.ult_charge = 0
        self.phase = "rise"
        self.gravity = False
        self.timer.start(config.METEOR_RISE_TIME)
        self.target_x, self.target_y = self.owner.rect.midbottom
        self.start_bottom = self.owner.rect.bottom
        self.owner.set_state("meteor")
        sounds.play("meteor_voice")
        sounds.play("meteor_rise")

    def update(self, dt, world, controls):
        self.owner.vx = 0
        self.owner.vy = 0
        self.timer.update(dt)
        if self.phase == "rise":
            # Spilleren flyttes bare på skjermen (draw_offset_y), ikke i banen.
            self.owner.draw_offset_y = -600 * self.timer.progress()
            if self.timer.done():
                self.phase = "aim"
                self.timer.start(config.METEOR_AIM_TIME)
                sounds.play("meteor_aim", loop=True)
        elif self.phase == "aim":
            self.move_target(dt, world.level, controls)
            if controls.get("meteor_pressed") or self.timer.done():
                self.start_fall()
        elif self.phase == "fall":
            self.owner.draw_offset_y = -600 * (1 - self.timer.progress())
            if self.timer.done():
                self.impact(world)
        elif self.phase == "land" and self.timer.done():
            self.end()

    def move_target(self, dt, level, controls):
        direction = 0
        if controls.get("left"):
            direction -= 1
        if controls.get("right"):
            direction += 1
        new_x = self.target_x + direction * config.METEOR_AIM_SPEED * dt
        ground = find_ground(level, new_x, self.start_bottom)
        test = self.owner.rect.copy()
        test.midbottom = (round(new_x), ground)
        # Ikke sikt inn i en vegg.
        if not level.rect_hits_solid(test):
            self.target_x = new_x
            self.target_y = ground

    def start_fall(self):
        sounds.stop("meteor_aim")
        self.phase = "fall"
        self.timer.start(config.METEOR_FALL_TIME)
        self.owner.set_position(round(self.target_x), self.target_y)

    def impact(self, world):
        self.phase = "land"
        self.timer.start(config.METEOR_LAND_TIME)
        self.owner.draw_offset_y = 0
        self.owner.set_state("land")
        x, y = self.owner.rect.midbottom
        world.effects.add(Shockwave(x, y, config.METEOR_RADIUS * 2, config.METEOR_COLOR, 0.45))
        world.effects.burst(x, y, 30, config.METEOR_COLOR, 450)
        world.effects.shake.start(10, 0.35)
        sounds.play("meteor_land")
        # Skaden fra Meteor Strike fyller ikke ult-måleren, ellers kunne man
        # bruke den igjen og igjen. Derfor kaller vi ikke on_damage_dealt her.
        dealt = damage_in_radius(world, x, y, config.METEOR_RADIUS, config.METEOR_MAX_DAMAGE,
                                 config.METEOR_MIN_DAMAGE, config.METEOR_PUSH, config.METEOR_LIFT)
        if dealt > 0:
            sounds.play("hit")

    def end(self):
        # Avbrytes Meteor (f.eks. av et fall i et hull), skal ikke sikte-lyden fortsette.
        sounds.stop("meteor_aim")
        super().end()

    def modify_damage(self, amount, knockback_x):
        """Mens spilleren er oppe i lufta kan ingenting treffe."""
        if self.phase in ("rise", "aim", "fall"):
            return 0
        return amount

    def focus_rect(self):
        """Kameraet følger siktet, ikke spilleren, mens man sikter."""
        if self.phase == "aim":
            rect = self.owner.rect.copy()
            rect.midbottom = (round(self.target_x), self.target_y)
            return rect
        return self.owner.rect

    def draw(self, surface, camera):
        if self.phase not in ("aim", "fall"):
            return
        x, y = camera.to_screen(round(self.target_x), self.target_y)
        radius = config.METEOR_RADIUS
        area = pygame.Rect(0, 0, radius * 2, radius // 2)
        area.center = (x, y)
        glow = pygame.Surface(area.size, pygame.SRCALPHA)
        pygame.draw.ellipse(glow, config.METEOR_COLOR + (60,), glow.get_rect())
        surface.blit(glow, area)
        pygame.draw.ellipse(surface, config.METEOR_COLOR, area, 3)
        pygame.draw.line(surface, config.METEOR_COLOR, (x, y - 12), (x, y + 12), 3)
        pygame.draw.line(surface, config.METEOR_COLOR, (x - 12, y), (x + 12, y), 3)


def find_ground(level, x, from_bottom):
    """Finner bakken under x. Vi begynner å lete to ruter over der spilleren stod,
    så man kan sikte opp på små trappetrinn, men ikke opp på høye plattformer."""
    col = int(x) // config.TILE
    row = from_bottom // config.TILE - 2
    while row < len(level.grid):
        if level.is_solid(col, row):
            return row * config.TILE
        row += 1
    return level.height + config.TILE * 4    # ingen bakke: rett i hullet
