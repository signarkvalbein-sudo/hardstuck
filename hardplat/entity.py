"""Entity: grunnklassen for alt som beveger seg i banen."""
import math
import pygame
import config
from timer import Timer

# Hvite utgaver av bilder (til treff-blink). Lages bare én gang per bilde.
white_images = {}


def white_version(image):
    """Et helt hvitt bilde med samme form, laget med en maske."""
    if image not in white_images:
        mask = pygame.mask.from_surface(image)
        white_images[image] = mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
    return white_images[image]


class Entity:
    """Noe med en hitbox, fart og tyngdekraft.

    x og y lagres som desimaltall i tillegg til rect, fordi pygame.Rect bare
    kan ha heltall. Uten dette ville små bevegelser (under 1 px) forsvunnet.
    """

    def __init__(self, x, y, width, height, max_hp=100):
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.midbottom = (x, y)
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.hit_wall = False
        self.uses_platforms = True    # bossen går gjennom plattformene
        self.facing = 1    # 1 = høyre, -1 = venstre
        self.draw_offset_y = 0    # flytter bare bildet, ikke hitboksen (brukes av Meteor Strike)
        self.max_hp = max_hp
        self.hp = max_hp
        self.dead = False
        self.invincible = Timer(0)        # usårbar så lenge denne går
        self.flash = Timer(config.HIT_FLASH_TIME)

    def set_position(self, x, y):
        """Flytter figuren slik at føttene står på (x, y)."""
        self.rect.midbottom = (x, y)
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0

    def angle_to(self, point):
        """Vinkelen (radianer) fra midten av figuren mot et punkt, f.eks. musa.

        0 er mot høyre, pi mot venstre og pi/2 rett ned (y øker nedover på
        skjermen). atan2 gir riktig vinkel i alle fire retninger, noe
        atan(dy / dx) ikke gjør (og den deler på null rett opp).
        """
        return math.atan2(point[1] - self.rect.centery, point[0] - self.rect.centerx)

    def update_timers(self, dt):
        self.invincible.update(dt)
        self.flash.update(dt)

    def take_damage(self, amount, knockback_x=0, knockback_y=0):
        """Trekker fra HP og gir tilbakeslag. Returnerer skaden som ble gitt.

        Returverdien er nyttig senere: evner kan da vite hvor mye skade de gjorde.
        """
        if self.dead or self.invincible.active():
            return 0
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.dead = True
        self.vx = knockback_x
        if knockback_y != 0:
            self.vy = knockback_y
        self.flash.start()
        return amount

    def draw_frame(self, surface, camera, image, anchor):
        """Tegner et bilde slik at ankerpunktet (føttene) havner midt under hitboksen.

        Når bildet er speilvendt, er ankerpunktet også speilvendt.
        """
        anchor_x, anchor_y = anchor
        if self.facing < 0:
            anchor_x = image.get_width() - anchor_x
        if self.flash.active():
            image = white_version(image)
        x, y = camera.to_screen(self.rect.centerx - anchor_x,
                                self.rect.bottom - anchor_y + self.draw_offset_y)
        surface.blit(image, (x, y))

    def apply_gravity(self, dt):
        self.vy += config.GRAVITY * dt
        if self.vy > config.MAX_FALL_SPEED:
            self.vy = config.MAX_FALL_SPEED

    def move_and_collide(self, level, dt):
        """Flytter figuren og dytter den ut av vegger, én akse om gangen.

        Første versjon flyttet x og y samtidig. Da visste ikke koden om vi
        traff en rute fra siden eller ovenfra, og figuren ble dyttet opp på
        toppen av vegg-ruter (den klatret opp veggen). Ved å flytte x først og
        y etterpå vet vi alltid hvilken retning vi kom fra.
        """
        self.hit_wall = False
        self.x += self.vx * dt
        self.rect.x = round(self.x)
        for tile in level.solid_rects_near(self.rect):
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                elif self.vx < 0:
                    self.rect.left = tile.right
                self.vx = 0
                self.hit_wall = True
        # Bare når vi traff en vegg setter vi x lik rect.x. Gjorde vi det hver
        # frame, ble desimalene kastet, og en fart under 0,5 px per frame
        # (sakte gange mens man lader slaget) ble rundet ned til null hver gang.
        if self.hit_wall:
            self.x = float(self.rect.x)

        old_bottom = self.rect.bottom
        self.y += self.vy * dt
        self.rect.y = round(self.y)
        for tile in level.solid_rects_near(self.rect):
            if self.rect.colliderect(tile):
                if self.vy > 0:
                    self.rect.bottom = tile.top
                elif self.vy < 0:
                    self.rect.top = tile.bottom
                self.vy = 0
        if self.uses_platforms and self.vy > 0:
            self.land_on_platform(level, old_bottom)
        self.y = float(self.rect.y)
        self.on_ground = self.check_ground(level)

    def land_on_platform(self, level, old_bottom):
        """Plattformer stopper oss bare når vi faller ned på dem ovenfra.

        Var føttene over toppen av plattformen før vi flyttet oss, lander vi.
        Kommer vi nedenfra, hopper vi rett gjennom.
        """
        for tile in level.platform_rects_near(self.rect):
            if self.rect.colliderect(tile) and old_bottom <= tile.top:
                self.rect.bottom = tile.top
                self.vy = 0

    def check_ground(self, level):
        """Står vi på noe? Vi sjekker en stripe på 1 px rett under føttene.

        Bare å se på om vi traff gulvet denne framen er ikke nok: når figuren
        står stille faller den mindre enn 1 px per frame, og da blinker
        on_ground mellom True og False.
        """
        if self.vy < 0:
            return False
        feet = pygame.Rect(self.rect.left, self.rect.bottom, self.rect.width, 1)
        if level.rect_hits_solid(feet):
            return True
        return self.uses_platforms and level.platform_under(self.rect)
