"""Fiender: Enemy er grunnklassen, Walker og Flyer er de to typene."""
import math
import pygame
import config
from animation import load_animation
from entity import Entity
from timer import Timer


class Enemy(Entity):
    """Det alle fiender har felles: tilstand, skade ved berøring og varsel.

    Hver fiende lager sin egen update(). Game kaller bare enemy.update(...)
    og trenger ikke vite hvilken type fiende det er (polymorfi).
    """

    def __init__(self, x, y, width, height, max_hp, damage):
        super().__init__(x, y, width, height, max_hp)
        self.damage = damage
        self.state = "patrol"
        self.state_timer = Timer(0)
        self.animations = {}
        self.anim_name = ""
        self.anchor = (width // 2, height)

    def set_state(self, new_state, duration=0):
        self.state = new_state
        self.state_timer.start(duration)

    def update(self, dt, level, player):
        raise NotImplementedError("Hver fiendetype må lage sin egen update()")

    def update_common(self, dt):
        """Kalles først i update() hos alle fiender."""
        self.update_timers(dt)
        self.state_timer.update(dt)
        if self.anim_name in self.animations:
            self.animations[self.anim_name].update(dt)

    def offset_to(self, player):
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        return dx, dy

    def face(self, player):
        dx, dy = self.offset_to(player)
        if dx > 0:
            self.facing = 1
        elif dx < 0:
            self.facing = -1

    def contact_damage(self):
        """Skaden ved berøring. Bossen overstyrer denne (charge gjør mer skade)."""
        return self.damage

    def is_dangerous(self):
        """Gjør fienden skade ved berøring nå? Ikke når den nettopp er truffet."""
        return not self.dead and self.state != "hurt"

    def take_damage(self, amount, knockback_x=0, knockback_y=0):
        dealt = super().take_damage(amount, knockback_x, knockback_y)
        if dealt > 0 and not self.dead:
            self.set_state("hurt", config.ENEMY_HURT_TIME)
        return dealt

    def draw(self, surface, camera):
        if self.anim_name in self.animations:
            image = self.animations[self.anim_name].current_frame(self.facing)
            self.draw_frame(surface, camera, image, self.anchor)
        if self.state == "alert":
            x, y = camera.to_screen(self.rect.centerx, self.rect.top - 20)
            draw_alert_mark(surface, x, y)


def draw_alert_mark(surface, x, y):
    """Et utropstegn i farefargen over fienden (varselet før angrep)."""
    pygame.draw.rect(surface, config.INK, (x - 5, y - 24, 10, 18))
    pygame.draw.rect(surface, config.DANGER, (x - 3, y - 22, 6, 14))
    pygame.draw.circle(surface, config.INK, (x, y + 2), 5)
    pygame.draw.circle(surface, config.DANGER, (x, y + 2), 3)


class Walker(Enemy):
    """Går frem og tilbake. Ser den spilleren, varsler den og stormer."""

    def __init__(self, x, y):
        w, h = config.WALKER_SIZE
        super().__init__(x, y, w, h, config.WALKER_HP, config.WALKER_DAMAGE)
        fw, fh = config.WALKER_FRAME
        self.animations = {
            "walk": load_animation("walker_walk", fw, fh, config.ANIM_FPS / 2),
            "attack": load_animation("walker_attack", fw, fh, config.ANIM_FPS),
        }
        self.anim_name = "walk"
        self.anchor = config.WALKER_ANCHOR

    def update(self, dt, level, player):
        self.update_common(dt)
        if self.state == "patrol":
            self.patrol(level, player)
        elif self.state == "alert":
            self.vx = 0
            if self.state_timer.done():
                self.set_state("charge", config.WALKER_CHARGE_TIME)
        elif self.state == "charge":
            self.vx = self.facing * config.WALKER_CHARGE_SPEED
            if self.hit_wall or self.edge_ahead(level) or self.state_timer.done():
                self.set_state("recover", config.WALKER_RECOVER_TIME)
        elif self.state in ("recover", "hurt"):
            self.vx *= 0.85    # bremser gradvis opp etter tilbakeslag
            if self.state_timer.done():
                self.set_state("patrol")
        self.apply_gravity(dt)
        self.move_and_collide(level, dt)
        if self.state in ("alert", "charge"):
            self.anim_name = "attack"
        else:
            self.anim_name = "walk"

    def patrol(self, level, player):
        self.vx = self.facing * config.WALKER_SPEED
        # hit_wall er fra forrige frame: snu hvis vi gikk inn i noe.
        if self.hit_wall or self.edge_ahead(level):
            self.facing = -self.facing
            self.vx = self.facing * config.WALKER_SPEED
        if self.on_ground and self.can_see(player):
            self.face(player)
            self.set_state("alert", config.WALKER_ALERT_TIME)

    def can_see(self, player):
        dx, dy = self.offset_to(player)
        return abs(dx) < config.WALKER_SIGHT and abs(dy) < 80 and not player.dead

    def edge_ahead(self, level):
        """Er det et hull rett foran føttene? Da skal walkeren snu."""
        if not self.on_ground:
            return False
        if self.facing > 0:
            x = self.rect.right + 2
        else:
            x = self.rect.left - 2
        col = x // config.TILE
        row = (self.rect.bottom + 2) // config.TILE
        return not level.is_solid(col, row)


class Flyer(Enemy):
    """Svever mot spilleren, varsler og stuper i en rett linje."""

    def __init__(self, x, y):
        w, h = config.FLYER_SIZE
        super().__init__(x, y, w, h, config.FLYER_HP, config.FLYER_DAMAGE)
        fw, fh = config.FLYER_FRAME
        self.animations = {"fly": load_animation("flyer_fly", fw, fh, config.ANIM_FPS)}
        self.anim_name = "fly"
        cx, cy = config.FLYER_CENTER
        self.anchor = (cx, cy + h // 2)   # gjør om fra midtpunkt til føtter
        self.state = "hover"
        self.dive_x = 0.0
        self.dive_y = 0.0
        self.time = 0.0

    def update(self, dt, level, player):
        self.update_common(dt)
        self.time += dt
        if self.state == "hover":
            self.hover(player)
        elif self.state == "alert":
            self.vx = 0
            self.vy = 0
            self.aim_at(player)
            if self.state_timer.done():
                self.set_state("dive", config.FLYER_DIVE_TIME)
        elif self.state == "dive":
            self.vx = self.dive_x * config.FLYER_DIVE_SPEED
            self.vy = self.dive_y * config.FLYER_DIVE_SPEED
        elif self.state == "recover":
            self.vx = 0
            self.vy = -config.FLYER_SPEED
            if self.state_timer.done():
                self.set_state("hover")
        elif self.state == "hurt":
            self.vx *= 0.9
            self.vy *= 0.9
            if self.state_timer.done():
                self.set_state("hover")
        self.move_and_collide(level, dt)
        if self.state == "dive":
            if self.hit_wall or self.on_ground or self.state_timer.done():
                self.set_state("recover", config.FLYER_RECOVER_TIME)

    def hover(self, player):
        dx, dy = self.offset_to(player)
        distance = math.hypot(dx, dy)
        if distance > config.FLYER_SIGHT or player.dead:
            # Ingen spiller i nærheten: dupp rolig opp og ned.
            self.vx = 0
            self.vy = math.sin(self.time * 3) * 25
            return
        self.face(player)
        # Fly mot et punkt et stykke over spilleren.
        target_dy = dy - config.FLYER_HOVER_HEIGHT
        length = max(1, math.hypot(dx, target_dy))
        self.vx = dx / length * config.FLYER_SPEED
        self.vy = target_dy / length * config.FLYER_SPEED
        if distance < config.FLYER_DIVE_RANGE:
            self.set_state("alert", config.FLYER_ALERT_TIME)

    def aim_at(self, player):
        """Retningen låses når varselet er over, så stupet går i en rett linje."""
        dx, dy = self.offset_to(player)
        length = max(1, math.hypot(dx, dy))
        self.dive_x = dx / length
        self.dive_y = dy / length
        self.face(player)

    def draw(self, surface, camera):
        if self.state == "alert":
            self.draw_aim_line(surface, camera)
        super().draw(surface, camera)

    def draw_aim_line(self, surface, camera):
        """Stiplet linje som viser hvor flyeren kommer til å stupe."""
        x, y = camera.to_screen(self.rect.centerx, self.rect.centery)
        for i in range(2, 12, 2):
            start = (x + self.dive_x * i * 18, y + self.dive_y * i * 18)
            end = (x + self.dive_x * (i + 1) * 18, y + self.dive_y * (i + 1) * 18)
            pygame.draw.line(surface, config.DANGER, start, end, 3)


def create_enemies(level):
    """Lager fiendene fra W og F i banefila."""
    enemies = []
    for kind, x, y in level.spawns:
        if kind == "W":
            enemies.append(Walker(x, y))
        elif kind == "F":
            enemies.append(Flyer(x, y))
    return enemies
