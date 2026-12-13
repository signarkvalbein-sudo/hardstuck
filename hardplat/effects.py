"""Effekter: sjokkbølger, partikler og skjermristing.

Effektene påvirker ikke spillet (de gjør ingen skade). De er bare til pynt.
"""
import math
import random
import pygame
import config
from timer import Timer


class Shockwave:
    """En ring som vokser ut fra et punkt og blir borte."""

    def __init__(self, x, y, radius, color, time=0.3):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.timer = Timer(time)
        self.timer.start()

    def update(self, dt):
        self.timer.update(dt)

    def finished(self):
        return self.timer.done()

    def draw(self, surface, camera):
        progress = self.timer.progress()
        radius = max(4, round(self.radius * progress))
        width = max(1, round(10 * (1 - progress)))
        x, y = camera.to_screen(self.x, self.y)
        # Flat ellipse, så det ser ut som en bølge langs bakken.
        rect = pygame.Rect(0, 0, radius * 2, radius)
        rect.center = (x, y)
        pygame.draw.ellipse(surface, self.color, rect, width)


class Particle:
    """En liten firkant som flyr ut og faller."""

    def __init__(self, x, y, vx, vy, color, life):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.timer = Timer(life)
        self.timer.start()

    def update(self, dt):
        self.timer.update(dt)
        self.vy += config.GRAVITY * 0.5 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def finished(self):
        return self.timer.done()

    def draw(self, surface, camera):
        size = max(1, round(6 * (1 - self.timer.progress())))
        x, y = camera.to_screen(self.x, self.y)
        pygame.draw.rect(surface, self.color, (round(x), round(y), size, size))


class ScreenShake:
    """Gir en tilfeldig forskyvning av kameraet så lenge den varer."""

    def __init__(self):
        self.timer = Timer(0)
        self.strength = 0
        self.rng = random.Random(1)

    def start(self, strength, time):
        # En svak risting skal ikke overstyre en sterk som allerede er i gang.
        if self.timer.active() and strength < self.strength:
            return
        self.strength = strength
        self.timer.start(time)

    def update(self, dt):
        self.timer.update(dt)

    def offset(self):
        if not self.timer.active():
            return 0, 0
        # Ristingen blir svakere mot slutten.
        power = self.strength * (1 - self.timer.progress())
        return self.rng.uniform(-power, power), self.rng.uniform(-power, power)


class Effects:
    """Holder styr på alle effektene som er i gang."""

    def __init__(self):
        self.items = []
        self.shake = ScreenShake()
        self.rng = random.Random(2)

    def add(self, item):
        self.items.append(item)

    def burst(self, x, y, count, color, speed=300):
        """Mange partikler i alle retninger fra ett punkt (f.eks. ved et treff)."""
        for i in range(count):
            angle = self.rng.uniform(0, 2 * math.pi)
            power = self.rng.uniform(0.3, 1.0) * speed
            vx = math.cos(angle) * power
            vy = math.sin(angle) * power - speed * 0.3
            self.add(Particle(x, y, vx, vy, color, self.rng.uniform(0.25, 0.55)))

    def update(self, dt):
        self.shake.update(dt)
        still_running = []
        for item in self.items:
            item.update(dt)
            if not item.finished():
                still_running.append(item)
        self.items = still_running

    def draw(self, surface, camera):
        for item in self.items:
            item.draw(surface, camera)
