"""Player: figuren spilleren styrer."""
import pygame
import config
import sounds
from abilities import PowerBlock, RocketPunch
from air_abilities import MeteorStrike
from animation import load_animation
from entity import Entity
from slam import SeismicSlam
from timer import Timer
from weapons import OffHand

# Tilstandene der spilleren styrer bevegelsen selv med tastene.
MOVE_STATES = ("idle", "run", "air")
# Hvilken knapp som starter hvilken evne. Rekkefølgen avgjør hva som vinner.
ABILITY_BUTTONS = [
    ("meteor_pressed", "meteor"),
    ("punch_pressed", "punch"),
    ("slam_pressed", "slam"),
    ("block_pressed", "block"),
]


def load_player_animations():
    """Én Animation per sprite-ark. Nøkkelen er tilstanden den hører til."""
    w, h = config.PLAYER_FRAME
    fps = config.ANIM_FPS
    names = {
        "jump": "player_jump", "fall": "player_fall", "hurt": "player_hurt",
        "charge": "player_charge", "punch": "player_punch",
        "punch_end": "player_punch_end", "block": "player_block",
        "slam_rise": "player_slam_rise", "slam_fall": "player_slam_fall",
        "land": "player_land", "meteor": "player_meteor",
    }
    animations = {
        "idle": load_animation("player_idle", w, h, fps / 3),
        "run": load_animation("player_run", w, h, fps),
    }
    for key in names:
        animations[key] = load_animation(names[key], w, h, fps)
    return animations


class Player(Entity):
    def __init__(self, x, y):
        super().__init__(x, y, config.PLAYER_W, config.PLAYER_H, config.PLAYER_HP)
        # Én tilstand om gangen i stedet for mange True/False (se notater/uke-4.md).
        self.state = "idle"
        self.state_timer = Timer(0)
        self.coyote_timer = 0.0
        # Hoppet kan kuttes bare hvis farten oppover kom fra et hopp,
        # ikke fra et tilbakeslag eller en evne.
        self.can_cut_jump = False
        # Komposisjon: spilleren *har* evner. Hver evne er sitt eget objekt.
        self.abilities = {
            "punch": RocketPunch(self),
            "slam": SeismicSlam(self),
            "block": PowerBlock(self),
            "meteor": MeteorStrike(self),
        }
        self.active_ability = None
        # Den lille hånda (knokeskudd og nærkamp) er også et eget objekt.
        self.off_hand = OffHand(self)
        self.empowered = False
        self.ult_charge = 0
        self.animations = load_player_animations()
        self.anim_name = "idle"
        # Stemmen: rop i lange fall og pust når man står stille (se update_voice).
        self.fall_time = 0.0
        self.yelled = False
        self.idle_time = 0.0
        self.breath_wait = 0.0

    def set_state(self, new_state):
        self.state = new_state

    def update(self, dt, world, controls):
        """controls er en dictionary med knappene som er trykket denne framen.

        Ved å ta inn en dictionary i stedet for å lese tastaturet her, trenger
        ikke Player å vite hvilke taster som brukes.
        """
        self.update_timers(dt)
        self.state_timer.update(dt)
        for ability in self.abilities.values():
            ability.cooldown.update(dt)
        if self.active_ability is not None:
            # Trykker man en annen evne, avbrytes denne. Den nye oppdateres fra neste frame.
            if not self.try_abilities(controls):
                self.active_ability.update(dt, world, controls)
        elif self.state in MOVE_STATES:
            self.run(controls)
            self.handle_jump(dt, controls)
            self.try_abilities(controls)
        elif self.state == "hurt" and self.state_timer.done():
            self.set_state("air")
        if self.active_ability is None or self.active_ability.gravity:
            self.apply_gravity(dt)
        self.move_and_collide(world.level, dt)
        if self.active_ability is not None:
            self.active_ability.after_move(world)
        self.update_move_state()
        # Hånda er ledig bare når spilleren styrer selv (ikke i en evne eller truffet).
        # Mens man sikter med slam er tilstanden idle/run/air, men evnen er i gang.
        free = self.state in MOVE_STATES and self.active_ability is None
        self.off_hand.update(dt, world, controls, free)
        self.update_animation(dt)
        self.update_voice(dt)

    def try_abilities(self, controls):
        """Starter evnen til knappen som er trykket. Returnerer True hvis en startet.

        Er en annen evne i gang, avbrytes den først (og får cooldown som vanlig).
        """
        for button, name in ABILITY_BUTTONS:
            ability = self.abilities[name]
            if not controls.get(button) or not ability.can_use():
                continue
            if self.active_ability is not None:
                if not self.active_ability.can_be_interrupted:
                    return False
                self.active_ability.end()
            self.use_ability(name)
            return True
        return False

    def use_ability(self, name):
        ability = self.abilities[name]
        if ability.can_use():
            self.active_ability = ability
            ability.active = True
            ability.start()

    def ability_ended(self):
        """Kalles av evnen når den er ferdig."""
        self.active_ability = None
        self.draw_offset_y = 0
        self.set_state("air")

    def on_damage_dealt(self, amount):
        """Kalles av evnene når de har gjort skade. Skade fyller ult-måleren."""
        was_full = self.ult_charge >= config.ULT_MAX
        self.ult_charge = min(config.ULT_MAX, self.ult_charge + amount)
        if not was_full and self.ult_charge >= config.ULT_MAX:
            sounds.play("meteor_ready")

    def focus_rect(self):
        """Det kameraet skal følge. Evnen bestemmer mens den er aktiv."""
        if self.active_ability is not None:
            return self.active_ability.focus_rect()
        return self.rect

    def update_move_state(self):
        """Velger idle, run eller air ut fra farten, men bare i bevegelses-tilstandene."""
        if self.state not in MOVE_STATES:
            return
        if not self.on_ground:
            self.set_state("air")
        elif self.vx != 0:
            self.set_state("run")
        else:
            self.set_state("idle")

    def take_damage(self, amount, knockback_x=0, knockback_y=0, blockable=True):
        if self.dead or self.invincible.active():
            return 0
        if self.active_ability is not None and blockable:
            reduced = self.active_ability.modify_damage(amount, knockback_x)
            if reduced <= 0:
                return 0
            if reduced < amount:
                return self.take_blocked_hit(reduced, knockback_x)
        dealt = super().take_damage(amount, knockback_x, knockback_y)
        if dealt > 0:
            sounds.play("hurt")
            self.invincible.start(config.INVINCIBLE_TIME)
            self.can_cut_jump = False
            if self.active_ability is not None:
                self.active_ability.end()     # et treff avbryter evnen
            if not self.dead:
                self.set_state("hurt")
                self.state_timer.start(config.HURT_TIME)
        return dealt

    def take_blocked_hit(self, amount, knockback_x):
        """Blokkert treff: litt skade, lite tilbakeslag, og vi fortsetter å blokkere."""
        dealt = super().take_damage(amount, knockback_x * 0.3, 0)
        sounds.play("block_hit")
        self.invincible.start(config.BLOCK_INVINCIBLE)
        return dealt

    def respawn(self, x, y, damage):
        """Etter et fall i et hull: mist HP og start på sjekkpunktet.

        Skaden trekkes direkte (ikke via take_damage), fordi et fall skal koste
        HP selv om man er usårbar etter et treff.
        """
        if self.active_ability is not None:
            self.active_ability.end()
        self.hp -= damage
        if self.hp <= 0:
            self.hp = 0
            self.dead = True
        self.set_position(x, y)
        self.set_state("idle")
        self.invincible.start(config.INVINCIBLE_TIME)
        # Ropet fra fallet får spille ferdig; det er ikke en landing.
        self.fall_time = 0.0
        self.yelled = False

    def run(self, controls):
        self.vx = 0
        if controls.get("left"):
            self.vx -= config.RUN_SPEED
        if controls.get("right"):
            self.vx += config.RUN_SPEED
        if self.vx > 0:
            self.facing = 1
        elif self.vx < 0:
            self.facing = -1

    def handle_jump(self, dt, controls):
        # Coyote time: man kan hoppe litt etter at man har gått utfor en kant.
        # Det føles mer rettferdig, siden øyet ikke ser nøyaktig hvor kanten slutter.
        if self.on_ground:
            self.coyote_timer = config.COYOTE_TIME
        else:
            self.coyote_timer -= dt
        if controls.get("jump_pressed") and self.coyote_timer > 0:
            self.vy = -config.JUMP_SPEED
            self.can_cut_jump = True
            self.coyote_timer = 0
            sounds.play("jump")
        # Slipper man hoppknappen på vei opp, blir hoppet kortere.
        if self.can_cut_jump and self.vy < 0 and not controls.get("jump_held"):
            self.vy *= config.JUMP_CUT
            self.can_cut_jump = False

    def update_voice(self, dt):
        """Stemmelydene som kommer av det spilleren gjør over tid, ikke av ett trykk."""
        # Rop etter FALL_YELL_TIME i fritt fall. Lander man, tones ropet ut.
        if self.state == "air" and self.vy > 0:
            self.fall_time += dt
            if self.fall_time >= config.FALL_YELL_TIME and not self.yelled:
                self.yelled = True
                sounds.play("fall")
        else:
            if self.yelled:
                sounds.stop("fall", 250)
            self.fall_time = 0.0
            self.yelled = False
        # På siste maske puster spilleren tungt hele tiden.
        low_hp = self.hp <= config.MASK_HP and not self.dead
        playing = sounds.is_playing("breath_low_hp")
        if low_hp and not playing:
            sounds.play("breath_low_hp", loop=True)
        elif playing and not low_hp:
            sounds.stop("breath_low_hp")
        # Står man stille en stund, puster spilleren ut (men ikke for ofte).
        self.breath_wait -= dt
        if self.state == "idle":
            self.idle_time += dt
        else:
            self.idle_time = 0.0
        if self.idle_time >= config.BREATH_IDLE_TIME and self.breath_wait <= 0 and not low_hp:
            sounds.play("breath")
            self.breath_wait = config.BREATH_PAUSE

    def animation_for_state(self):
        if self.state == "air":
            if self.vy < 0:
                return "jump"
            return "fall"
        return self.state

    def update_animation(self, dt):
        name = self.animation_for_state()
        if name != self.anim_name:
            self.anim_name = name
            self.animations[name].reset()
        self.animations[name].update(dt)

    def draw(self, surface, camera):
        # Blinker mens spilleren er usårbar, så man ser at man ikke kan ta skade.
        if not self.invincible.active() or int(self.invincible.time_left * 15) % 2 == 1:
            image = self.animations[self.anim_name].current_frame(self.facing)
            self.draw_frame(surface, camera, image, config.PLAYER_ANCHOR)
            if self.empowered:
                self.draw_empowered_glow(surface, camera)
            if self.active_ability is not None:
                self.active_ability.draw(surface, camera)
        # Hagl og slag tegnes oppå spilleren, og uten blinking.
        self.off_hand.draw(surface, camera)

    def draw_empowered_glow(self, surface, camera):
        """Lilla glød på hanska når neste Rocket Punch er Empowered.

        Først ble gløden tegnet bak spilleren, men da dekket hanska den helt.
        Nå tegnes den etterpå med BLEND_RGB_ADD, som legger fargen til det
        som er der fra før. Da lyser hanska lilla i stedet for å bli dekket.
        """
        x, y = camera.to_screen(self.rect.centerx + self.facing * 12, self.rect.centery + 2)
        glow = pygame.Surface((56, 56))
        pygame.draw.circle(glow, (60, 25, 90), (28, 28), 28)
        pygame.draw.circle(glow, (110, 50, 170), (28, 28), 16)
        surface.blit(glow, (x - 28, y - 28), special_flags=pygame.BLEND_RGB_ADD)
