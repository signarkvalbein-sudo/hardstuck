"""Bakgrunnsmusikk med pygame.mixer.music.

Musikken strømmes fra fila mens den spilles, i stedet for å lastes inn i
minnet som lydeffektene. Det passer for lange spor (2-4 minutter).

Banen spiller sporene i config.LEVEL_MUSIC etter hverandre, om og om igjen.
Når spilleren går inn i boss-rommet, bytter musikken til config.BOSS_MUSIC.
Et bytte tones over: det gamle sporet tones ut, og når det er stille, tones
det nye inn. Derfor må update() kalles hver frame.
"""
import os
import pygame
import config

playlist = []      # sporene som spilles etter hverandre
index = 0          # hvilket spor i playlist som spilles nå
waiting = None     # sporet som skal starte når det gamle er tonet ut
paused = False
enabled = False


def init():
    """Kalles etter sounds.init(), som starter lydkortet."""
    global enabled
    enabled = pygame.mixer.get_init() is not None


def play_level():
    start_playlist(config.LEVEL_MUSIC)


def play_boss():
    start_playlist([config.BOSS_MUSIC])


def start_playlist(tracks):
    global playlist, index, waiting
    if list(tracks) == playlist:
        return        # denne musikken spiller allerede, så den startes ikke på nytt
    playlist = list(tracks)
    index = 0
    waiting = playlist[0]
    if enabled and pygame.mixer.music.get_busy():
        pygame.mixer.music.fadeout(config.MUSIC_FADE_MS)


def fade_out():
    """Toner ut musikken uten å starte noe nytt (etter seieren)."""
    global playlist, waiting
    playlist = []
    waiting = None
    if enabled:
        pygame.mixer.music.fadeout(config.MUSIC_FADE_MS)


def pause():
    global paused
    paused = True
    if enabled:
        pygame.mixer.music.pause()


def unpause():
    global paused
    paused = False
    if enabled:
        pygame.mixer.music.unpause()


def update():
    """Starter neste spor når det forrige er ferdig eller tonet ut."""
    global waiting, index
    if not enabled or paused or pygame.mixer.music.get_busy():
        return
    if waiting is None:
        if not playlist:
            return
        index = (index + 1) % len(playlist)    # sporet ble ferdig: ta det neste
        waiting = playlist[index]
    pygame.mixer.music.load(os.path.join(config.MUSIC_DIR, waiting))
    pygame.mixer.music.set_volume(config.MUSIC_VOLUME * config.MUSIC_TRACK_VOLUME.get(waiting, 1.0))
    waiting = None
    # Bare ett spor (boss-musikken): spill det i loop. Flere: ett om gangen.
    loops = 0
    if len(playlist) == 1:
        loops = -1
    pygame.mixer.music.play(loops, fade_ms=config.MUSIC_FADE_MS)
