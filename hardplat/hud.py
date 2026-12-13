"""HUD: det som tegnes oppå spillet (HP-masker, tekst og skjermer)."""
import math
import pygame
import config

# Fonter lages bare én gang per størrelse. pygame.font.Font er treg å lage.
fonts = {}


def get_font(size):
    if size not in fonts:
        fonts[size] = pygame.font.Font(None, size)
    return fonts[size]


def draw_text(surface, text, size, color, center):
    image = get_font(size).render(text, True, color)
    rect = image.get_rect(center=center)
    # En mørk skygge bak gjør teksten lesbar oppå bakgrunnen.
    shadow = get_font(size).render(text, True, config.INK)
    surface.blit(shadow, rect.move(2, 2))
    surface.blit(image, rect)


def draw_masks(surface, player):
    """Én maske per 30 HP. En maske kan være delvis full (f.eks. etter blokk)."""
    count = player.max_hp // config.MASK_HP
    for i in range(count):
        hp_in_mask = player.hp - i * config.MASK_HP
        hp_in_mask = max(0, min(hp_in_mask, config.MASK_HP))
        draw_mask(surface, 24 + i * 34, 20, hp_in_mask / config.MASK_HP)


def mask_points(x, y):
    """Formen på en maske: rund nederst og to små horn på toppen."""
    return [(x, y + 6), (x + 5, y), (x + 9, y + 7), (x + 17, y + 7), (x + 21, y),
            (x + 26, y + 6), (x + 26, y + 20), (x + 20, y + 30), (x + 6, y + 30), (x, y + 20)]


def draw_mask(surface, x, y, fill):
    points = mask_points(x, y)
    pygame.draw.polygon(surface, config.HUD_EMPTY, points)
    if fill > 0:
        # Tegn bare den nederste delen av den fulle masken (fylles nedenfra).
        height = round(31 * fill)
        surface.set_clip(pygame.Rect(x, y + 31 - height, 27, height))
        pygame.draw.polygon(surface, config.HUD_COLOR, points)
        surface.set_clip(None)
    pygame.draw.polygon(surface, config.INK, points, 3)


def draw_overlay(surface, alpha):
    """Mørk, halvgjennomsiktig flate over hele skjermen."""
    shade = pygame.Surface((config.SCREEN_W, config.SCREEN_H), pygame.SRCALPHA)
    shade.fill((5, 5, 10, alpha))
    surface.blit(shade, (0, 0))


def draw_lost_screen(surface):
    draw_overlay(surface, 170)
    middle = config.SCREEN_W // 2
    draw_text(surface, "DU DØDE", 96, config.DANGER, (middle, 220))
    draw_text(surface, "Trykk R for å prøve igjen", 36, config.HUD_COLOR, (middle, 310))


# Evnene som vises som ikoner under maskene, med tasten som skrift.
# (Først lå de nederst, men da dekket de gulvet der spilleren går.)
ABILITY_ICONS = [("punch", "J"), ("slam", "Shift"), ("block", "E"), ("shot", "M1"), ("melee", "M5")]


def find_action(player, name):
    """Evnene ligger i player.abilities, knokeskudd og nærkamp i player.off_hand."""
    if name in player.abilities:
        return player.abilities[name]
    return player.off_hand.attacks[name]


def draw_abilities(surface, player):
    x = 24
    y = 64
    for name, label in ABILITY_ICONS:
        glow = name == "punch" and player.empowered
        draw_cooldown_icon(surface, x, y, find_action(player, name), label, glow)
        if name == "shot":
            draw_ammo(surface, x, y + 46, player.off_hand.attacks["shot"])
        x += 50
    draw_ult_meter(surface, x + 20, y + 18, player.ult_charge / config.ULT_MAX)


def draw_ammo(surface, x, y, shot):
    """Fire små ruter under ikonet: fylt for hvert skudd som er igjen."""
    for i in range(config.SHOT_AMMO):
        color = config.GAUNTLET_HOT if i < shot.ammo else config.HUD_EMPTY
        pygame.draw.rect(surface, config.INK, (x + i * 10 - 1, y - 1, 9, 9))
        pygame.draw.rect(surface, color, (x + i * 10, y, 7, 7))


def draw_cooldown_icon(surface, x, y, ability, label, glow):
    box = pygame.Rect(x, y, 38, 38)
    pygame.draw.rect(surface, config.INK, box.inflate(6, 6))
    pygame.draw.rect(surface, config.GAUNTLET, box)
    if not ability.cooldown.ready():
        # Mørk del som krymper etter hvert som cooldownen går ned.
        left = ability.cooldown.time_left / ability.cooldown.duration
        pygame.draw.rect(surface, config.HUD_EMPTY, (x, y, 38, round(38 * left)))
    if glow:
        pygame.draw.rect(surface, config.EMPOWER_COLOR, box.inflate(6, 6), 4)
    elif ability.active:
        pygame.draw.rect(surface, config.HUD_COLOR, box.inflate(6, 6), 3)
    draw_text(surface, label, 20, config.HUD_COLOR, box.center)


def draw_ult_meter(surface, x, y, fill):
    """Rund måler for Meteor Strike. Fylles av skaden du gjør."""
    pygame.draw.circle(surface, config.INK, (x, y), 24)
    pygame.draw.circle(surface, config.HUD_EMPTY, (x, y), 20)
    if fill >= 1:
        pygame.draw.circle(surface, config.METEOR_COLOR, (x, y), 20)
    elif fill > 0:
        ring = pygame.Rect(0, 0, 40, 40)
        ring.center = (x, y)
        start = math.pi / 2
        pygame.draw.arc(surface, config.METEOR_COLOR, ring, start, start + fill * 2 * math.pi, 6)
    draw_text(surface, "Q", 22, config.HUD_COLOR, (x, y))


def draw_boss_bar(surface, boss):
    """HP-bar nederst på skjermen med navnet over."""
    width = 520
    x = (config.SCREEN_W - width) // 2
    y = config.SCREEN_H - 34
    draw_text(surface, "BELLWARDEN", 26, config.HUD_COLOR, (config.SCREEN_W // 2, y - 16))
    pygame.draw.rect(surface, config.INK, (x - 4, y - 4, width + 8, 18))
    pygame.draw.rect(surface, config.HUD_EMPTY, (x, y, width, 10))
    fill = round(width * boss.hp / boss.max_hp)
    pygame.draw.rect(surface, config.DANGER, (x, y, fill, 10))


def draw_won_screen(surface, seconds):
    draw_overlay(surface, 150)
    middle = config.SCREEN_W // 2
    minutes = int(seconds) // 60
    rest = int(seconds) % 60
    draw_text(surface, "SEIER", 110, config.HUD_COLOR, (middle, 210))
    draw_text(surface, "Tid: %d:%02d" % (minutes, rest), 40, config.GAUNTLET_HOT, (middle, 290))
    draw_text(surface, "Trykk R for å spille igjen", 32, config.HUD_COLOR, (middle, 340))


CONTROLS = [
    ("A / D eller piltaster", "Gå"),
    ("Mellomrom / W", "Hopp (hold for høyere hopp)"),
    ("Hold J eller høyre mus", "Rocket Punch (slipp for å slå)"),
    ("Venstre mus / K", "Knokeskudd (sikt med musa, 4 skudd)"),
    ("MB5 (sideknapp) / L", "Nærkampslag"),
    ("Hold Shift", "Seismic Slam (sikt med musa, slipp)"),
    ("E", "Power Block (trykk igjen for å ta ned)"),
    ("Q", "Meteor Strike (A/D for å sikte, Q for å slippe)"),
    ("Esc", "Pause"),
    ("F1", "Debug-visning"),
]


def draw_controls_screen(surface):
    draw_overlay(surface, 190)
    middle = config.SCREEN_W // 2
    draw_text(surface, "KONTROLLER", 64, config.HUD_COLOR, (middle, 60))
    y = 120
    for key, action in CONTROLS:
        image = get_font(30).render(key, True, config.GAUNTLET_HOT)
        surface.blit(image, image.get_rect(midright=(middle - 20, y)))
        image = get_font(30).render(action, True, config.HUD_COLOR)
        surface.blit(image, image.get_rect(midleft=(middle + 20, y)))
        y += 36
    draw_text(surface, "Esc eller Enter for å gå tilbake", 26, config.MENU_DIM, (middle, config.SCREEN_H - 40))


def draw_pause_screen(surface):
    draw_overlay(surface, 150)
    middle = config.SCREEN_W // 2
    draw_text(surface, "PAUSE", 96, config.HUD_COLOR, (middle, 220))
    draw_text(surface, "Esc for å fortsette   ·   M for meny", 32, config.HUD_COLOR, (middle, 300))


def draw_debug(surface, camera, game):
    """F1: hitbokser, tilstander og FPS. Brukes til å finne feil mens man spiller."""
    player = game.player
    pygame.draw.rect(surface, (80, 255, 120), camera.apply(player.rect), 1)
    if player.active_ability is not None and player.state == "punch":
        pygame.draw.rect(surface, (255, 255, 0), camera.apply(player.abilities["punch"].fist_rect()), 1)
    melee = player.off_hand.attacks["melee"]
    if melee.active:
        pygame.draw.rect(surface, (255, 255, 0), camera.apply(melee.hit_box()), 1)
    for enemy in game.world.enemies:
        box = camera.apply(enemy.rect)
        pygame.draw.rect(surface, (255, 70, 70), box, 1)
        draw_small(surface, "%s %d" % (enemy.state, round(enemy.hp)), box.left, box.top - 14)
    boss = game.boss
    if boss is not None and boss.state in ("smash_windup", "smash"):
        pygame.draw.rect(surface, (255, 255, 0), camera.apply(boss.smash_zone()), 1)
    lines = [
        "FPS: %d" % round(game.clock.get_fps()),
        "spiller: %s  hp %d  ult %d" % (player.state, round(player.hp), round(player.ult_charge)),
        "vx %d  vy %d  bakke %s" % (round(player.vx), round(player.vy), player.on_ground),
        "pos %d, %d   kamera %d, %d" % (player.rect.x, player.rect.y, camera.x, camera.y),
        "fiender: %d   effekter: %d" % (len(game.world.enemies), len(game.world.effects.items)),
    ]
    if boss is not None:
        lines.append("boss: %s  fase %d  hp %d" % (boss.state, boss.phase, round(boss.hp)))
    y = 12
    for line in lines:
        draw_small(surface, line, config.SCREEN_W - 330, y)
        y += 18


def draw_crosshair(surface, pos):
    """Sikte-krysset der musa er. Tegnes med mørk kant, så det synes på alle bakgrunner."""
    x, y = pos
    for color, width in ((config.INK, 5), (config.HUD_COLOR, 2)):
        pygame.draw.circle(surface, color, (x, y), 10, width)
        # Fire streker med et hull i midten, så man ser hva man sikter på.
        pygame.draw.line(surface, color, (x - 16, y), (x - 6, y), width)
        pygame.draw.line(surface, color, (x + 6, y), (x + 16, y), width)
        pygame.draw.line(surface, color, (x, y - 16), (x, y - 6), width)
        pygame.draw.line(surface, color, (x, y + 6), (x, y + 16), width)
    pygame.draw.circle(surface, config.GAUNTLET_HOT, (x, y), 2)


def draw_small(surface, text, x, y):
    image = get_font(20).render(text, True, (255, 255, 120))
    surface.blit(image, (x, y))
