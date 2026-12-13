"""Seismic Slam: hold Shift for å sikte med musa, slipp for å kaste deg i en bue.

Første versjon gikk slakt opp og frem og så rett ned. Nå følger slammen en
jevn kastebue (samme tyngdekraft hele veien), og den kan siktes i 360 grader.
"""
import math
import pygame
import config
import sounds
from abilities import Ability
from air_abilities import damage_in_radius
from effects import Shockwave
from timer import Timer

PREVIEW_DT = 1 / 60


def lands_on_platform(level, rect, old_bottom):
    """Faller rect ned på en plattform ovenfra? (Samme regel som Entity bruker.)"""
    for tile in level.platform_rects_near(rect):
        if rect.colliderect(tile) and old_bottom <= tile.top:
            return True
    return False


def predict_path(level, rect, vx, vy):
    """Regner ut buen et rektangel tar med fart (vx, vy). Brukes av sikte-indikatoren.

    Fysikken er den samme som når spilleren faktisk flyr: flytt x, så y, og
    legg til tyngdekraft. Treffer vi en vegg, stopper farten sidelengs. Treffer
    vi bakken, er vi framme. Returnerer føttenes posisjon for hvert steg, og om
    vi landet innen SLAM_PREVIEW_STEPS steg.
    """
    rect = rect.copy()
    x, y = float(rect.x), float(rect.y)
    points = []
    for i in range(config.SLAM_PREVIEW_STEPS):
        x += vx * PREVIEW_DT
        rect.x = round(x)
        if level.rect_hits_solid(rect):
            x -= vx * PREVIEW_DT
            rect.x = round(x)
            vx = 0
        old_bottom = rect.bottom
        y += vy * PREVIEW_DT
        rect.y = round(y)
        if level.rect_hits_solid(rect) or (vy > 0 and lands_on_platform(level, rect, old_bottom)):
            if vy > 0:
                return points, True
            y -= vy * PREVIEW_DT        # traff taket: stopp oppover og fall
            rect.y = round(y)
            vy = 0
        points.append(rect.midbottom)
        vy = min(vy + config.SLAM_GRAVITY * PREVIEW_DT, config.MAX_FALL_SPEED)
    return points, False


class SeismicSlam(Ability):
    """Sikt (hold Shift), fly i en bue mot musa og slå ned med en sjokkbølge."""

    def __init__(self, owner):
        super().__init__(owner, config.SLAM_COOLDOWN)
        self.phase = ""
        self.angle = 0.0
        self.path = []
        self.path_lands = False
        self.land_timer = Timer(config.SLAM_LAND_TIME)

    def start(self):
        # Sikte-fasen: spilleren styrer som vanlig, og tilstanden (idle/run/air) beholdes.
        self.phase = "aim"
        self.path = []

    def aim_angle(self, aim):
        """Vinkelen mot musa. Uten mus: rett fram."""
        if aim is None:
            return 0.0 if self.owner.facing > 0 else math.pi
        return self.owner.angle_to(aim)

    def launch_velocity(self):
        """Farten slammen starter med.

        Fra bakken legges SLAM_HOP til oppover. Uten den ville sikting rett fram
        landet med en gang, og sikting rett ned gir da et lite hopp på stedet.
        I lufta får man bare retningen, så sikter man ned, stuper man.
        """
        vx = math.cos(self.angle) * config.SLAM_SPEED_X
        vy = math.sin(self.angle) * config.SLAM_SPEED_Y
        if self.owner.on_ground:
            vy -= config.SLAM_HOP
        return vx, vy

    def update(self, dt, world, controls):
        if self.phase == "aim":
            self.update_aim(dt, world, controls)
        elif self.phase == "flight":
            owner = self.owner
            owner.vy = min(owner.vy + config.SLAM_GRAVITY * dt, config.MAX_FALL_SPEED)
            owner.set_state("slam_rise" if owner.vy < 0 else "slam_fall")
        elif self.phase == "land":
            self.owner.vx = 0
            self.land_timer.update(dt)
            if self.land_timer.done():
                self.end()

    def update_aim(self, dt, world, controls):
        owner = self.owner
        owner.run(controls)
        owner.handle_jump(dt, controls)
        self.angle = self.aim_angle(controls.get("aim"))
        if abs(math.cos(self.angle)) > 0.01:
            owner.facing = 1 if math.cos(self.angle) > 0 else -1
        vx, vy = self.launch_velocity()
        self.path, self.path_lands = predict_path(world.level, owner.rect, vx, vy)
        if not controls.get("slam_held"):
            self.launch()

    def launch(self):
        self.phase = "flight"
        self.gravity = False          # slammen har sin egen tyngdekraft (SLAM_GRAVITY)
        self.owner.vx, self.owner.vy = self.launch_velocity()
        self.owner.set_state("slam_rise")
        sounds.play("slam_start")

    def after_move(self, world):
        if self.phase == "flight" and self.owner.on_ground and self.owner.vy >= 0:
            self.land(world)

    def modify_damage(self, amount, knockback_x):
        """Mens spilleren flyr, tar den ikke kontaktskade.

        Uten dette fløy man rett inn i fienden man prøvde å treffe og tok skade
        før man landet (funnet i kjøretest, se notater/uke-6.md).
        """
        if self.phase == "flight":
            return 0
        return amount

    def land(self, world):
        self.phase = "land"
        self.land_timer.start()
        self.owner.vx = 0
        self.owner.set_state("land")
        x, y = self.owner.rect.midbottom
        world.effects.add(Shockwave(x, y, config.SLAM_RADIUS * 2, config.GAUNTLET_HOT))
        world.effects.burst(x, y, 14, config.EDGE_COLOR, 250)
        world.effects.shake.start(5, 0.2)
        sounds.play("slam_land")
        dealt = damage_in_radius(world, x, y, config.SLAM_RADIUS, config.SLAM_DAMAGE,
                                 config.SLAM_DAMAGE, config.SLAM_PUSH, config.SLAM_LIFT)
        if dealt > 0:
            sounds.play("hit")
        self.owner.on_damage_dealt(dealt)

    def draw(self, surface, camera):
        """Sikte-indikatoren: prikker langs buen og en ring der man lander."""
        if self.phase != "aim":
            return
        for i in range(2, len(self.path), 3):
            x, y = camera.to_screen(*self.path[i])
            pygame.draw.circle(surface, config.INK, (x, y), 5)
            pygame.draw.circle(surface, config.GAUNTLET_HOT, (x, y), 3)
        if self.path_lands and self.path:
            # Ringen er like bred som sjokkbølgen, så man ser hva som blir truffet.
            x, y = camera.to_screen(*self.path[-1])
            area = pygame.Rect(0, 0, config.SLAM_RADIUS * 2, 18)
            area.center = (x, y)
            pygame.draw.ellipse(surface, config.INK, area.inflate(4, 4), 3)
            pygame.draw.ellipse(surface, config.GAUNTLET_HOT, area, 2)
