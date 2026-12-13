"""Parallax: bakgrunn i flere lag som beveger seg i ulik fart.
"""
import random
import pygame
import config


def layer_shift(camera_pos, depth):
    """Hvor langt et lag er flyttet når kameraet står på camera_pos.

    depth 0 står helt stille, depth 1 følger kameraet akkurat som banen,
    og depth over 1 beveger seg fortere enn banen (forgrunn).
    """
    return camera_pos * depth


def tile_positions(shift, image_width, screen_width):
    """x-posisjonene der bildet må tegnes for å dekke hele skjermen.

    Bildet gjentas sidelengs. Vi starter ved -(shift % bredde), som alltid
    er mellom -bredde og 0, og legger til kopier til skjermen er dekket.
    """
    x = -(shift % image_width)
    positions = []
    while x < screen_width:
        positions.append(x)
        x += image_width
    return positions


class ParallaxLayer:
    def __init__(self, image, depth, y_offset=0):
        self.image = image
        self.depth = depth
        self.y_offset = y_offset

    def draw(self, surface, camera):
        cam_x, cam_y = camera.offset()
        shift_x = layer_shift(cam_x, self.depth)
        # Vertikal parallax er svakere, så horisonten ikke hopper når man hopper.
        y = self.y_offset - layer_shift(cam_y, self.depth * config.PARALLAX_VERTICAL)
        width = self.image.get_width()
        for x in tile_positions(shift_x, width, config.SCREEN_W):
            surface.blit(self.image, (round(x), round(y)))


class ParallaxBackground:
    """En liste med lag som tegnes bakfra og frem."""

    def __init__(self, layers):
        self.layers = layers

    def draw(self, surface, camera):
        for layer in self.layers:
            layer.draw(surface, camera)


# ---------------------------------------------------------------------------
# Lagene lages med kode én gang ved oppstart. Hver funksjon maler på en flate.
# random.Random(seed) gjør at bakgrunnen blir lik hver gang spillet starter.
# ---------------------------------------------------------------------------

def new_layer_image():
    return pygame.Surface((config.PARALLAX_WIDTH, config.SCREEN_H), pygame.SRCALPHA)


def paint_sky(surface):
    """Vertikal gradient fra mørk himmel øverst til lys tåke ved horisonten."""
    top = config.BG_DARK
    bottom = config.BG_LIGHT
    height = surface.get_height()
    for y in range(height):
        t = y / (height - 1)
        color = (
            round(top[0] + (bottom[0] - top[0]) * t),
            round(top[1] + (bottom[1] - top[1]) * t),
            round(top[2] + (bottom[2] - top[2]) * t),
        )
        pygame.draw.line(surface, color, (0, y), (surface.get_width(), y))


def paint_far(surface, rng):
    """Fjerne søyler med buer mellom, nesten i tåkefargen."""
    color = config.FAR_COLOR
    ground = config.SCREEN_H - 70
    x = 20
    while x < surface.get_width() - 120:
        width = rng.randint(26, 44)
        height = rng.randint(220, 380)
        pygame.draw.rect(surface, color, (x, ground - height, width, height + 70))
        gap = rng.randint(90, 160)
        # Noen ganger en bue over til neste søyle.
        if rng.random() < 0.6 and x + width + gap + 44 < surface.get_width():
            arch = pygame.Rect(x + width // 2, ground - height - 10, gap + width, 140)
            pygame.draw.arc(surface, color, arch, 0, 3.1416, 14)
        x += width + gap
    pygame.draw.rect(surface, color, (0, ground, surface.get_width(), 70))


def paint_mid(surface, rng):
    """Ruiner med vinduer og hengende røtter fra taket."""
    color = config.MID_COLOR
    ground = config.SCREEN_H - 50
    for i in range(config.MID_RUIN_COUNT):
        width = rng.randint(80, 160)
        height = rng.randint(120, 260)
        x = rng.randint(0, surface.get_width() - width)
        paint_ruin(surface, rng, color, x, ground, width, height)
    for i in range(config.MID_ROOT_COUNT):
        x = rng.randint(10, surface.get_width() - 10)
        paint_root(surface, rng, color, x, rng.randint(60, 200), 4)
    pygame.draw.rect(surface, color, (0, ground, surface.get_width(), 50))


def paint_ruin(surface, rng, color, x, ground, width, height):
    """En ødelagt vegg: takket topp og et buet vindu som er hull i veggen."""
    points = [(x, ground)]
    steps = 5
    for i in range(steps + 1):
        px = x + width * i // steps
        points.append((px, ground - height + rng.randint(0, 50)))
    points.append((x + width, ground))
    pygame.draw.polygon(surface, color, points)
    window = pygame.Rect(x + width // 3, ground - height + 80, width // 3, 70)
    # Å tegne med alfa 0 på en SRCALPHA-flate lager et gjennomsiktig hull.
    # Et rektangel med en sirkel oppå blir et buet vindu.
    pygame.draw.rect(surface, (0, 0, 0, 0), window)
    pygame.draw.circle(surface, (0, 0, 0, 0), window.midtop, window.width // 2)


def paint_root(surface, rng, color, x, length, thickness):
    """En rot som henger ned fra taket og bukter seg litt."""
    points = []
    y = 0
    while y < length:
        points.append((x + rng.randint(-6, 6), y))
        y += 20
    if len(points) > 1:
        pygame.draw.lines(surface, color, False, points, thickness)


def paint_near(surface, rng):
    """Mørke silhuetter: steiner og spisse former som stikker opp."""
    color = config.NEAR_COLOR
    ground = config.SCREEN_H - 30
    for i in range(config.NEAR_SHAPE_COUNT):
        width = rng.randint(60, 140)
        height = rng.randint(80, 200)
        x = rng.randint(0, surface.get_width() - width)
        tip = x + rng.randint(width // 4, 3 * width // 4)
        pygame.draw.polygon(surface, color, [(x, ground), (tip, ground - height), (x + width, ground)])
    for i in range(config.NEAR_ROOT_COUNT):
        x = rng.randint(10, surface.get_width() - 10)
        paint_root(surface, rng, color, x, rng.randint(40, 120), 7)
    pygame.draw.rect(surface, color, (0, ground, surface.get_width(), 30))


def paint_front(surface, rng):
    """Forgrunn: nesten svart gress langs bunnen. Tegnes foran spilleren."""
    color = config.FRONT_COLOR
    bottom = config.SCREEN_H
    for i in range(config.FRONT_GRASS_COUNT):
        x = rng.randint(0, surface.get_width() - 12)
        height = rng.randint(14, 56)
        lean = rng.randint(-10, 10)
        pygame.draw.polygon(surface, color, [(x, bottom), (x + 5 + lean, bottom - height), (x + 10, bottom)])


def make_background():
    """Lager de fire bakgrunnslagene (bak spilleren)."""
    rng = random.Random(config.PARALLAX_SEED)
    sky = pygame.Surface((config.SCREEN_W, config.SCREEN_H))
    paint_sky(sky)
    far = new_layer_image()
    paint_far(far, rng)
    mid = new_layer_image()
    paint_mid(mid, rng)
    near = new_layer_image()
    paint_near(near, rng)
    return ParallaxBackground([
        ParallaxLayer(sky, config.SKY_DEPTH),
        ParallaxLayer(far, config.FAR_DEPTH),
        ParallaxLayer(mid, config.MID_DEPTH),
        ParallaxLayer(near, config.NEAR_DEPTH),
    ])


def make_foreground():
    """Forgrunnslaget tegnes etter spilleren, så det ligger foran."""
    rng = random.Random(config.PARALLAX_SEED + 1)
    front = new_layer_image()
    paint_front(front, rng)
    return ParallaxBackground([ParallaxLayer(front, config.FRONT_DEPTH, config.FRONT_Y_OFFSET)])
