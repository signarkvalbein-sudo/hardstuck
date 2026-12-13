"""Bellwarden: bossen på slutten av banen."""
import random
import pygame
import config
import sounds
from animation import load_animation
from enemies import Enemy
from entity import Entity

# Hvilket sprite-ark som vises i hver tilstand.
STATE_SPRITES = {
    "sleep": "idle", "idle": "idle", "walk": "walk", "recover": "plant",
    "smash_windup": "raise", "smash": "smash", "charge_windup": "crouch",
    "charge": "charge", "stagger": "stagger", "roar": "roar",
    "quake_windup": "raise", "quake": "plant",
}


class QuakeWave:
    """En bølge som går langs gulvet. Kan ikke blokkeres; stå på en plattform."""

    def __init__(self, x, floor_y, direction):
        w, h = config.BOSS_WAVE_SIZE
        self.rect = pygame.Rect(0, 0, w, h)
        self.rect.midbottom = (x, floor_y)
        self.x = float(self.rect.x)
        self.direction = direction
        self.finished = False

    def update(self, dt, level):
        self.x += self.direction * config.BOSS_QUAKE_SPEED * dt
        self.rect.x = round(self.x)
        if level.rect_hits_solid(self.rect.inflate(0, -8)):
            self.finished = True

    def draw(self, surface, camera):
        r = camera.apply(self.rect)
        points = [r.bottomleft, (r.left + 8, r.top + 16), (r.centerx, r.top),
                  (r.right - 8, r.top + 16), r.bottomright]
        pygame.draw.polygon(surface, config.DANGER, points)
        pygame.draw.polygon(surface, config.INK, points, 3)


class Bellwarden(Enemy):
    """Tilstandsmaskin: idle → walk → (smash_windup → smash | charge_windup → charge) → recover.
    I fase 2 kommer også roar og quake_windup → quake."""

    def __init__(self, x, y):
        w, h = config.BOSS_SIZE
        super().__init__(x, y, w, h, config.BOSS_HP, config.BOSS_CONTACT_DAMAGE)
        fw, fh = config.BOSS_FRAME
        self.animations = {}
        for name in set(STATE_SPRITES.values()):
            self.animations[name] = load_animation("boss_" + name, fw, fh, config.ANIM_FPS / 3)
        self.anim_name = "idle"
        self.anchor = config.BOSS_ANCHOR
        self.phase = 1
        self.state = "sleep"
        self.waves = []
        self.attack_count = 0
        self.smash_sound_played = False
        self.rng = random.Random(4)
        # Bossen er for høy til å gå under plattformene, så den går gjennom dem.
        self.uses_platforms = False

    def wake(self):
        self.set_state("idle", 1.0)

    def time_for(self, seconds):
        """Pauser og varsler blir kortere i fase 2."""
        if self.phase == 2:
            return seconds * config.BOSS_PHASE2_SPEEDUP
        return seconds

    def update(self, dt, level, player):
        self.update_common(dt)
        if self.state == "idle":
            self.vx = 0
            self.face(player)
            if self.state_timer.done():
                self.choose_attack(player)
        elif self.state == "walk":
            self.face(player)
            self.vx = self.facing * config.BOSS_WALK_SPEED
            dx, dy = self.offset_to(player)
            if abs(dx) < config.BOSS_NEAR or self.state_timer.done():
                self.start_smash()
        elif self.state == "charge":
            self.vx = self.facing * config.BOSS_CHARGE_SPEED
        else:
            self.vx = 0
            self.update_timed_states(player)
        self.apply_gravity(dt)
        self.move_and_collide(level, dt)
        if self.state == "charge" and self.hit_wall:
            self.start_stagger()
        self.update_waves(dt, level, player)
        self.anim_name = STATE_SPRITES[self.state]

    def update_timed_states(self, player):
        """Tilstander som bare venter på at tiden går ut, og så går videre."""
        # Smash-lyden starter med et sus før smellet, så den må starte litt før slaget.
        if (self.state == "smash_windup" and not self.smash_sound_played
                and self.state_timer.time_left <= config.BOSS_SMASH_SOUND_LEAD):
            self.smash_sound_played = True
            sounds.play("boss_smash")
        if not self.state_timer.done():
            return
        if self.state == "smash_windup":
            self.set_state("smash", config.BOSS_SMASH_TIME)
            self.do_smash(player)
        elif self.state == "charge_windup":
            self.set_height(config.BOSS_CHARGE_HEIGHT)
            self.set_state("charge")
        elif self.state == "quake_windup":
            self.do_quake()
            self.set_state("quake", 0.6)
        elif self.state == "smash":
            self.set_state("recover", self.time_for(config.BOSS_RECOVER_TIME))
        elif self.state in ("recover", "stagger", "quake"):
            self.set_state("idle", self.time_for(config.BOSS_IDLE_TIME))
        elif self.state == "roar":
            self.phase = 2
            self.set_state("idle", 0.3)

    def choose_attack(self, player):
        self.attack_count += 1
        # I fase 2 kommer quake hvert tredje angrep.
        if self.phase == 2 and self.attack_count % 3 == 0:
            self.set_state("quake_windup", config.BOSS_QUAKE_WINDUP)
            return
        dx, dy = self.offset_to(player)
        if abs(dx) < config.BOSS_NEAR:
            self.start_smash()
        elif self.rng.random() < 0.65:
            self.set_state("charge_windup", self.time_for(config.BOSS_CHARGE_WINDUP))
            sounds.play("boss_charge")
        else:
            self.set_state("walk", config.BOSS_WALK_TIME)

    def start_smash(self):
        self.set_state("smash_windup", self.time_for(config.BOSS_SMASH_WINDUP))
        self.smash_sound_played = False

    def smash_zone(self):
        """Området foran bossen som klokka treffer."""
        zone = pygame.Rect(0, 0, config.BOSS_SMASH_RANGE, config.BOSS_SMASH_HEIGHT)
        zone.bottom = self.rect.bottom
        if self.facing > 0:
            zone.left = self.rect.centerx
        else:
            zone.right = self.rect.centerx
        return zone

    def do_smash(self, player):
        if self.smash_zone().colliderect(player.rect):
            player.take_damage(config.BOSS_SMASH_DAMAGE, self.facing * 450, -300)

    def do_quake(self):
        sounds.play("boss_quake")
        self.waves.append(QuakeWave(self.rect.centerx, self.rect.bottom, 1))
        self.waves.append(QuakeWave(self.rect.centerx, self.rect.bottom, -1))

    def update_waves(self, dt, level, player):
        still_moving = []
        for wave in self.waves:
            wave.update(dt, level)
            if wave.rect.colliderect(player.rect):
                player.take_damage(config.BOSS_QUAKE_DAMAGE, wave.direction * 300, -350, blockable=False)
            if not wave.finished:
                still_moving.append(wave)
        self.waves = still_moving

    def start_stagger(self):
        """Løp inn i veggen: svimmel en stund. Det er spillerens sjanse."""
        self.set_height(config.BOSS_SIZE[1])
        self.set_state("stagger", config.BOSS_STAGGER_TIME)
        sounds.play("boss_wall")

    def set_height(self, height):
        """Endrer høyden på hitboksen, men lar føttene stå der de står."""
        bottom = self.rect.bottom
        self.rect.height = height
        self.rect.bottom = bottom
        self.y = float(self.rect.y)

    def is_dangerous(self):
        return not self.dead and self.state not in ("sleep", "stagger", "roar")

    def contact_damage(self):
        if self.state == "charge":
            return config.BOSS_CHARGE_DAMAGE
        return self.damage

    def take_damage(self, amount, knockback_x=0, knockback_y=0):
        """Bossen er for tung til å dyttes, og den brøler (usårbar) ved 50 % HP."""
        if self.state in ("sleep", "roar"):
            return 0
        # Vi hopper over Enemy.take_damage, fordi bossen ikke skal få «hurt»-tilstanden.
        dealt = Entity.take_damage(self, amount, 0, 0)
        if self.phase == 1 and self.hp <= self.max_hp / 2 and not self.dead:
            self.set_height(config.BOSS_SIZE[1])
            self.set_state("roar", config.BOSS_ROAR_TIME)
            sounds.play("boss_roar")
        return dealt

    def draw(self, surface, camera):
        self.draw_warnings(surface, camera)
        super().draw(surface, camera)
        for wave in self.waves:
            wave.draw(surface, camera)

    def draw_warnings(self, surface, camera):
        """Varsler i farefargen før hvert angrep (sone, stiplet linje, glødende gulv)."""
        if self.state == "smash_windup":
            zone = camera.apply(self.smash_zone())
            shade = pygame.Surface(zone.size, pygame.SRCALPHA)
            shade.fill(config.DANGER + (round(40 + 80 * self.state_timer.progress()),))
            surface.blit(shade, zone)
            pygame.draw.rect(surface, config.DANGER, zone, 2)
        elif self.state == "charge_windup":
            x, y = camera.to_screen(self.rect.centerx, self.rect.bottom - 30)
            for i in range(1, 14):
                start = x + self.facing * i * 50
                pygame.draw.line(surface, config.DANGER, (start, y), (start + self.facing * 28, y), 4)
        elif self.state == "quake_windup":
            x, y = camera.to_screen(self.rect.centerx, self.rect.bottom)
            width = round(900 * self.state_timer.progress())
            pygame.draw.rect(surface, config.DANGER, (x - width // 2, y - 4, width, 6))
