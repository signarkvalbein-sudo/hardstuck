"""Level: leser banen fra en tekstfil og holder styr på hvilke ruter som er faste."""
import pygame
import config

# Tegnene i banefila. Alt som ikke er en vegg blir luft når vi har lest det.
WALL = "#"
GATE = "G"
PLATFORM = "="     # plattform man kan hoppe opp gjennom og stå på
PLATFORM_THICKNESS = 12


class Level:
    """Banen som et rutenett av tegn (én streng per rad).
    """

    def __init__(self, lines):
        self.grid = []
        self.start_pos = (0, 0)
        self.spawns = []        # liste med (type, x, y), f.eks. ("W", 320, 480)
        self.checkpoints = []   # liste med (x, y)
        self.gate_tiles = []    # liste med (kolonne, rad)
        self.gate_closed = False
        self.read_lines(lines)
        self.width = len(self.grid[0]) * config.TILE
        self.height = len(self.grid) * config.TILE
        self.image = None       # tegnes først når det trengs (se draw)

    def read_lines(self, lines):
        """Går gjennom hvert tegn og husker hvor ting skal starte."""
        for row, line in enumerate(lines):
            line = line.rstrip("\n")
            new_row = ""
            for col, char in enumerate(line):
                # Figurer står med føttene på bunnen av sin rute.
                foot_x = col * config.TILE + config.TILE // 2
                foot_y = (row + 1) * config.TILE
                if char == "P":
                    self.start_pos = (foot_x, foot_y)
                    self.checkpoints.append((foot_x, foot_y))
                elif char == "C":
                    self.checkpoints.append((foot_x, foot_y))
                elif char in "WFB":
                    self.spawns.append((char, foot_x, foot_y))
                elif char == GATE:
                    self.gate_tiles.append((col, row))
                if char == WALL or char == GATE or char == PLATFORM:
                    new_row += char
                else:
                    new_row += "."
            self.grid.append(new_row)

    def count_tiles(self):
        """Antall vegg-ruter i banen. Brukes til å avgjøre om man har nådd 100% fullført."""
        total = 0
        for row in self.grid:
            total += row.count(WALL)
        return total

    def is_solid(self, col, row):
        """Sjekker om ruta er fast. Utenfor banen til sidene regnes som vegg."""
        if col < 0 or col >= len(self.grid[0]):
            return True
        if row < 0 or row >= len(self.grid):
            return False    # over og under banen er åpent (man kan falle ut)
        char = self.grid[row][col]
        if char == WALL:
            return True
        return char == GATE and self.gate_closed

    def is_platform(self, col, row):
        if col < 0 or col >= len(self.grid[0]) or row < 0 or row >= len(self.grid):
            return False
        return self.grid[row][col] == PLATFORM

    def solid_rects_near(self, rect):
        """Lager rektangler for faste ruter som rect kan treffe.

        Vi sjekker bare rutene rundt rect i stedet for hele banen. Det er mye
        raskere enn å gå gjennom alle 2000 rutene hver gang.
        """
        t = config.TILE
        rects = []
        for row in range(rect.top // t - 1, rect.bottom // t + 2):
            for col in range(rect.left // t - 1, rect.right // t + 2):
                if self.is_solid(col, row):
                    rects.append(pygame.Rect(col * t, row * t, t, t))
        return rects

    def platform_rects_near(self, rect):
        """Som solid_rects_near, men for plattformer (bare den øverste delen av ruta)."""
        t = config.TILE
        rects = []
        for row in range(rect.top // t - 1, rect.bottom // t + 2):
            for col in range(rect.left // t - 1, rect.right // t + 2):
                if self.is_platform(col, row):
                    rects.append(pygame.Rect(col * t, row * t, t, PLATFORM_THICKNESS))
        return rects

    def platform_under(self, rect):
        """Står rect nøyaktig oppå en plattform?"""
        feet = pygame.Rect(rect.left, rect.bottom, rect.width, 1)
        for tile in self.platform_rects_near(feet):
            if feet.colliderect(tile) and rect.bottom == tile.top:
                return True
        return False

    def rect_hits_solid(self, rect):
        for tile in self.solid_rects_near(rect):
            if rect.colliderect(tile):
                return True
        return False

    def draw(self, surface, camera):
        if self.image is None:
            self.image = self.render()
        # Vi tegner bare den delen av det store bildet som kameraet ser.
        ox, oy = camera.offset()
        visible = pygame.Rect(ox, oy, config.SCREEN_W, config.SCREEN_H)
        surface.blit(self.image, (0, 0), visible)
        if self.gate_closed:
            self.draw_gate(surface, camera)

    def draw_gate(self, surface, camera):
        """Porten tegnes for seg selv, fordi den kan endre seg (åpen/lukket)."""
        t = config.TILE
        for col, row in self.gate_tiles:
            x, y = camera.to_screen(col * t, row * t)
            pygame.draw.rect(surface, config.INK, (x, y, t, t))
            for bar in range(3):
                pygame.draw.rect(surface, config.EDGE_COLOR, (x + 4 + bar * 10, y, 4, t))

    def gate_x(self):
        """x-koordinaten til høyre kant av porten (0 hvis banen ikke har port)."""
        if len(self.gate_tiles) == 0:
            return 0
        col, row = self.gate_tiles[0]
        return (col + 1) * config.TILE

    def render(self):
        """Tegner hele banen én gang til et stort bilde.
        Å tegne 2000 ruter hver frame er unødvendig når de aldri endrer seg.
        """
        image = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        for row in range(len(self.grid)):
            for col in range(len(self.grid[0])):
                if self.grid[row][col] == WALL:
                    self.draw_tile(image, col, row)
                elif self.grid[row][col] == PLATFORM:
                    self.draw_platform(image, col, row)
        for x, y in self.checkpoints:
            self.draw_lantern(image, x, y)
        return image

    def draw_platform(self, image, col, row):
        """En tynn planke med blek kant oppå."""
        t = config.TILE
        plank = pygame.Rect(col * t, row * t, t, PLATFORM_THICKNESS)
        pygame.draw.rect(image, config.INK, plank)
        pygame.draw.rect(image, config.TILE_COLOR, plank.inflate(0, -6))
        pygame.draw.rect(image, config.EDGE_COLOR, (plank.x, plank.y + 2, t, 3))

    def draw_lantern(self, image, x, y):
        """Sjekkpunkt: en stolpe med en lykt, så spilleren ser hvor man starter igjen."""
        pygame.draw.rect(image, config.INK, (x - 3, y - 46, 6, 46))
        pygame.draw.circle(image, config.BG_LIGHT, (x, y - 52), 13)
        pygame.draw.circle(image, config.INK, (x, y - 52), 9)
        pygame.draw.circle(image, config.HUD_COLOR, (x, y - 52), 6)

    def draw_tile(self, image, col, row):
        t = config.TILE
        x = col * t
        y = row * t
        pygame.draw.rect(image, config.TILE_COLOR, (x, y, t, t))
        # Blekkstrek på alle sider som vender mot luft gir den tegnede stilen.
        if not self.is_wall(col, row - 1):
            pygame.draw.rect(image, config.INK, (x, y, t, 4))
            # Blek kant oppå flater man kan stå på.
            pygame.draw.rect(image, config.EDGE_COLOR, (x, y + 2, t, 3))
        if not self.is_wall(col, row + 1):
            pygame.draw.rect(image, config.INK, (x, y + t - 3, t, 3))
        if not self.is_wall(col - 1, row):
            pygame.draw.rect(image, config.INK, (x, y, 3, t))
        if not self.is_wall(col + 1, row):
            pygame.draw.rect(image, config.INK, (x + t - 3, y, 3, t))

    def is_wall(self, col, row):
        """Som is_solid, men bare for vanlige vegger (brukes når vi tegner)."""
        if row < 0 or row >= len(self.grid):
            return False
        if col < 0 or col >= len(self.grid[0]):
            return True
        return self.grid[row][col] == WALL


def load_level(filename):
    """Leser en banefil og lager et Level-objekt."""
    with open(filename, encoding="utf-8") as file:
        lines = file.read().splitlines()
    return Level(lines)
