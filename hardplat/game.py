"""Game: spill-løkka. Leser input, oppdaterer alt og tegner.

Spillet har tilstander i self.state:
"menu", "controls", "playing", "paused", "lost" og "won".
"""
import pygame
import config
import hud
import music
import sounds
from boss import Bellwarden
from camera import Camera
from enemies import create_enemies
from level import load_level
from menu import Menu
from parallax import make_background, make_foreground
from player import Player
from world import World

# Hvilken tast som betyr hvilken handling mens man spiller.
ACTION_KEYS = {
    pygame.K_SPACE: "jump", pygame.K_w: "jump", pygame.K_UP: "jump",
    pygame.K_j: "punch", pygame.K_e: "block", pygame.K_q: "meteor",
    pygame.K_LSHIFT: "slam", pygame.K_RSHIFT: "slam",
    pygame.K_k: "shot", pygame.K_l: "melee",
}
# Museknapper: 1 = venstre, 3 = høyre, MELEE_MOUSE_BUTTON = MB5 (sideknapp).
MOUSE_ACTIONS = {1: "shot", 3: "punch", config.MELEE_MOUSE_BUTTON: "melee"}

class Game:
    def __init__(self):
        # Mindre lydbuffer (512) gjør at lyden kommer med en gang, ikke litt etter slaget.
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        sounds.init()
        music.init()
        # SCALED gjør at vi alltid tegner i 960x540, og pygame skalerer opp
        # bildet til vinduet. Da slipper vi å tenke på skjermstørrelse i koden.
        self.screen = pygame.display.set_mode(
            (config.SCREEN_W, config.SCREEN_H), pygame.SCALED | pygame.RESIZABLE)
        pygame.display.set_caption(config.TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        # Bakgrunnen lages én gang her, ikke hver frame (se notater/uke-3.md).
        self.background = make_background()
        self.foreground = make_foreground()
        # Knapper som ble trykket ned akkurat denne framen (f.eks. "jump").
        self.pressed = set()
        self.menu = Menu("HARD PLAT LITE", ["Start", "Kontroller", "Avslutt"])
        self.show_debug = False
        # Vi lager banen med en gang, så den kan vises bak menyen.
        self.start_new_game()
        self.state = "menu"

    def start_new_game(self):
        """Lager banen, spilleren og fiendene på nytt (ved start og etter tap)."""
        sounds.stop_loops()
        music.play_level()
        self.level = load_level(config.LEVEL_FILE)
        x, y = self.level.start_pos
        self.player = Player(x, y)
        self.world = World(self.level, create_enemies(self.level))
        self.boss = None
        for kind, bx, by in self.level.spawns:
            if kind == "B":
                self.boss = Bellwarden(bx, by)
                self.world.enemies.append(self.boss)
        self.play_time = 0.0
        self.checkpoint = self.level.start_pos
        self.camera = Camera(self.level.width, self.level.height)
        self.camera.snap_to(self.player.rect)
        self.state = "playing"

    def run(self):
        while self.running:
            # dt = sekunder siden forrige frame. Da går spillet like fort
            # uansett hvor mange FPS maskinen klarer.
            dt = self.clock.tick(config.FPS) / 1000
            if dt > config.MAX_DT:
                dt = config.MAX_DT
            self.handle_events()
            music.update()
            self.update(dt)
            self.draw()
        pygame.quit()

    def handle_events(self):
        self.pressed = set()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.handle_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button in MOUSE_ACTIONS:
                if self.state == "playing":
                    self.pressed.add(MOUSE_ACTIONS[event.button])

    def handle_key(self, key):
        """Hva en tast gjør, kommer an på hvilken tilstand spillet er i."""
        if key == pygame.K_F1:
            self.show_debug = not self.show_debug
        elif self.state == "menu":
            self.handle_menu_choice(self.menu.handle_key(key))
        elif self.state == "controls":
            if key in (pygame.K_ESCAPE, pygame.K_RETURN):
                self.state = "menu"
        elif self.state == "playing":
            if key == pygame.K_ESCAPE:
                self.state = "paused"
                sounds.pause()
                music.pause()
            elif key in ACTION_KEYS:
                self.pressed.add(ACTION_KEYS[key])
        elif self.state == "paused":
            if key == pygame.K_ESCAPE:
                self.state = "playing"
                sounds.unpause()
                music.unpause()
            elif key == pygame.K_m:
                self.state = "menu"
                sounds.stop_loops()
                sounds.unpause()
                music.unpause()
        elif key == pygame.K_r:          # tap- eller seier-skjermen
            self.start_new_game()
        elif key == pygame.K_ESCAPE:
            self.state = "menu"

    def handle_menu_choice(self, choice):
        if choice == "Start":
            self.start_new_game()
        elif choice == "Kontroller":
            self.state = "controls"
        elif choice == "Avslutt":
            self.running = False

    def read_controls(self):
        """Gjør tastaturet om til en dictionary som Player forstår."""
        keys = pygame.key.get_pressed()
        mouse = pygame.mouse.get_pressed()
        return {
            "left": keys[pygame.K_a] or keys[pygame.K_LEFT],
            "right": keys[pygame.K_d] or keys[pygame.K_RIGHT],
            "jump_pressed": "jump" in self.pressed,
            "jump_held": keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP],
            "punch_pressed": "punch" in self.pressed,
            "punch_held": keys[pygame.K_j] or mouse[2],
            "block_pressed": "block" in self.pressed,
            "slam_pressed": "slam" in self.pressed,
            "slam_held": keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT],
            "meteor_pressed": "meteor" in self.pressed,
            "shot_pressed": "shot" in self.pressed,
            "aim": self.mouse_in_world(),
            "melee_pressed": "melee" in self.pressed,
        }

    def mouse_in_world(self):
        """Musa er i skjermkoordinater. Legger vi til kameraet, får vi punktet i banen.

        Med pygame.SCALED gir get_pos() koordinater i 960x540, uansett vindusstørrelse.
        """
        mouse_x, mouse_y = pygame.mouse.get_pos()
        return mouse_x + self.camera.x, mouse_y + self.camera.y

    def update(self, dt):
        if self.state != "playing":
            return
        # Hit-stop: alt står stille et lite øyeblikk etter et tungt treff.
        if self.world.hit_stop.active():
            self.world.hit_stop.update(dt)
            return
        self.play_time += dt
        self.player.update(dt, self.world, self.read_controls())
        self.update_enemies(dt)
        self.check_contact_damage()
        self.update_checkpoint()
        self.check_fall()
        self.world.effects.update(dt)
        self.camera.follow(self.player.focus_rect(), dt)
        self.camera.shake_x, self.camera.shake_y = self.world.effects.shake.offset()
        self.check_gate()
        if self.player.dead:
            self.state = "lost"
            sounds.stop_loops()
            sounds.play("die")
        elif self.boss is not None and self.boss.dead:
            self.state = "won"
            sounds.stop_loops()
            music.fade_out()

    def check_gate(self):
        """Når spilleren går inn i arenaen, lukkes porten og bossen våkner."""
        if self.level.gate_closed or self.boss is None:
            return
        if self.player.rect.left > self.level.gate_x() + config.GATE_TRIGGER:
            self.level.gate_closed = True
            self.boss.wake()
            sounds.play("gate")
            music.play_boss()        # boss-rommet: bytt til boss-musikken
            self.world.effects.shake.start(6, 0.4)

    def update_enemies(self, dt):
        alive = []
        for enemy in self.world.enemies:
            enemy.update(dt, self.level, self.player)
            # Fiender som dør eller faller ut av banen fjernes fra lista.
            if not enemy.dead and enemy.rect.top < self.level.height:
                alive.append(enemy)
        self.world.enemies = alive

    def check_contact_damage(self):
        for enemy in self.world.enemies:
            if enemy.is_dangerous() and enemy.rect.colliderect(self.player.rect):
                # Dytt spilleren bort fra fienden.
                direction = 1
                if self.player.rect.centerx < enemy.rect.centerx:
                    direction = -1
                kx, ky = config.CONTACT_KNOCKBACK
                self.player.take_damage(enemy.contact_damage(), direction * kx, ky)

    def update_checkpoint(self):
        """Det siste sjekkpunktet spilleren har gått forbi, blir det nye startstedet."""
        for point in self.level.checkpoints:
            if self.checkpoint[0] < point[0] <= self.player.rect.centerx:
                self.checkpoint = point
                sounds.play("checkpoint")

    def check_fall(self):
        if self.player.rect.top > self.level.height:
            # Roper ikke spilleren allerede (langt fall), roper den nå.
            if not self.player.yelled:
                sounds.play("fall")
            x, y = self.checkpoint
            self.player.respawn(x, y, config.MASK_HP)
            self.camera.snap_to(self.player.rect)

    def draw(self):
        # Rekkefølgen bestemmer hva som ligger foran: bakgrunn, bane, figurer, forgrunn, HUD.
        self.background.draw(self.screen, self.camera)
        self.level.draw(self.screen, self.camera)
        for enemy in self.world.enemies:
            enemy.draw(self.screen, self.camera)
        self.player.draw(self.screen, self.camera)
        self.world.effects.draw(self.screen, self.camera)
        self.foreground.draw(self.screen, self.camera)
        # Mens man spiller, er musepekeren byttet ut med et eget sikte-kryss.
        pygame.mouse.set_visible(self.state != "playing")
        if self.state in ("menu", "controls"):
            self.draw_menus()
        else:
            self.draw_hud()
        pygame.display.flip()

    def draw_hud(self):
        hud.draw_masks(self.screen, self.player)
        hud.draw_abilities(self.screen, self.player)
        if self.boss is not None and self.level.gate_closed:
            hud.draw_boss_bar(self.screen, self.boss)
        if self.show_debug:
            hud.draw_debug(self.screen, self.camera, self)
        if self.state == "playing":
            hud.draw_crosshair(self.screen, pygame.mouse.get_pos())
        if self.state == "paused":
            hud.draw_pause_screen(self.screen)
        elif self.state == "lost":
            hud.draw_lost_screen(self.screen)
        elif self.state == "won":
            hud.draw_won_screen(self.screen, self.play_time)

    def draw_menus(self):
        if self.state == "menu":
            self.menu.draw(self.screen)
        else:
            hud.draw_controls_screen(self.screen)
