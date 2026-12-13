"""Menu: en enkel liste med valg som styres med piltastene og Enter."""
import pygame
import config
import hud
import sounds


class Menu:
    def __init__(self, title, options):
        self.title = title
        self.options = options
        self.selected = 0

    def handle_key(self, key):
        """Flytter markøren, eller returnerer valget når man trykker Enter.

        Returnerer None når ingenting er valgt ennå. Da kan Game bestemme hva
        som skal skje, og Menu trenger ikke vite noe om resten av spillet.
        """
        if key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.options)
            sounds.play("menu_move")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.options)
            sounds.play("menu_move")
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            sounds.play("menu_confirm")
            return self.options[self.selected]
        return None

    def draw(self, surface):
        hud.draw_overlay(surface, 120)
        middle = config.SCREEN_W // 2
        hud.draw_text(surface, self.title, 84, config.HUD_COLOR, (middle, 150))
        for i in range(len(self.options)):
            y = 270 + i * 56
            color = config.MENU_DIM
            if i == self.selected:
                color = config.GAUNTLET_HOT
                hud.draw_text(surface, ">", 44, config.GAUNTLET, (middle - 130, y))
            hud.draw_text(surface, self.options[i], 44, color, (middle, y))
        hud.draw_text(surface, "Piltaster / W S for å velge, Enter for å bekrefte", 24,
                      config.MENU_DIM, (middle, config.SCREEN_H - 40))
