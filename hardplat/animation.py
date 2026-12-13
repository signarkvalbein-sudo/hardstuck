"""SpriteSheet og Animation. Brukes av alle figurene i spillet."""
import os
import pygame

SPRITE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sprites")

# Ark som allerede er lastet. Ti walkere skal ikke laste samme bilde ti ganger.
loaded_sheets = {}


class SpriteSheet:
    """Et bilde med flere rammer ved siden av hverandre (en «strip»)."""

    def __init__(self, image, frame_width, frame_height):
        self.frames = []
        count = image.get_width() // frame_width
        for i in range(count):
            area = pygame.Rect(i * frame_width, 0, frame_width, frame_height)
            self.frames.append(image.subsurface(area))


def load_sheet(name, frame_width, frame_height):
    """Laster assets/sprites/<name>.png og deler det i rammer."""
    if name not in loaded_sheets:
        image = pygame.image.load(os.path.join(SPRITE_FOLDER, name + ".png"))
        # convert_alpha gjør tegningen mye raskere, men krever at vinduet finnes.
        # Finnes det ikke noe vindu, hopper vi over det.
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()
        loaded_sheets[name] = SpriteSheet(image, frame_width, frame_height)
    return loaded_sheets[name]


class Animation:
    """Spiller av en liste med rammer med et gitt antall bilder i sekundet."""

    def __init__(self, frames, fps=10, loop=True):
        self.frames = frames
        self.fps = fps
        self.loop = loop
        self.time = 0.0
        # Speilvendte rammer lages bare én gang. transform.flip hver frame
        # ville laget et nytt bilde 60 ganger i sekundet for hver figur.
        self.flipped_frames = None

    def reset(self):
        self.time = 0.0

    def update(self, dt):
        self.time += dt

    def frame_index(self):
        index = int(self.time * self.fps)
        if self.loop:
            return index % len(self.frames)
        # En animasjon som ikke looper blir stående på siste ramme.
        return min(index, len(self.frames) - 1)

    def finished(self):
        return not self.loop and self.time * self.fps >= len(self.frames)

    def current_frame(self, facing=1):
        """Rammen som skal vises nå. facing = -1 gir et speilvendt bilde."""
        index = self.frame_index()
        if facing >= 0:
            return self.frames[index]
        if self.flipped_frames is None:
            self.flipped_frames = []
            for frame in self.frames:
                self.flipped_frames.append(pygame.transform.flip(frame, True, False))
        return self.flipped_frames[index]


def load_animation(name, frame_width, frame_height, fps=10, loop=True):
    """Snarvei: last et ark og lag en Animation av det."""
    sheet = load_sheet(name, frame_width, frame_height)
    return Animation(sheet.frames, fps, loop)
