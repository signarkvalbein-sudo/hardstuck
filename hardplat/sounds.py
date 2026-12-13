"""Lydeffekter: lastes én gang i init(), og spilles av ved navn med play("jump").

Hvilke filer hvert navn bruker, og hvor høyt, står i config.SOUNDS. Har et navn
flere filer (melee_01 ... melee_10), velges en tilfeldig hver gang, men aldri
den samme to ganger på rad. Da høres ikke slagene så like ut.

Er init() ikke kalt, eller finnes det ikke noe lydkort, gjør
play() ingenting. Da kan resten av koden spille lyder uten å sjekke det selv.
"""
import glob
import os
import random
import pygame
import config

sounds = {}          # navn -> liste med pygame.mixer.Sound
last_choice = {}     # navn -> hvilken versjon som ble spilt sist
looping = set()      # navn på lyder som går i loop (stoppes ved ny runde, tap og seier)


def init():
    """Starter lydkortet og laster alle lydene i config.SOUNDS."""
    try:
        pygame.mixer.init()
    except pygame.error:
        return        # ingen lyd på denne maskinen: spillet går uten
    pygame.mixer.set_num_channels(config.SOUND_CHANNELS)
    for name in config.SOUNDS:
        pattern, volume = config.SOUNDS[name]
        files = sorted(glob.glob(os.path.join(config.SOUND_DIR, pattern)))
        sounds[name] = []
        for path in files:
            sound = pygame.mixer.Sound(path)
            sound.set_volume(volume * config.SOUND_VOLUME)
            sounds[name].append(sound)


def play(name, volume=1.0, loop=False):
    """Spiller lyden. volume skalerer volumet i config (f.eks. 0.5 = halvparten)."""
    if not sounds.get(name):
        return
    versions = sounds[name]
    choice = random.randrange(len(versions))
    if len(versions) > 1 and choice == last_choice.get(name):
        choice = (choice + 1) % len(versions)
    last_choice[name] = choice
    loops = 0
    if loop:
        loops = -1
        looping.add(name)
    channel = versions[choice].play(loops)
    if channel is not None:
        channel.set_volume(volume)


def stop(name, fade_ms=100):
    """Toner ut lyden (alle versjoner av den). fade_ms gjør at den ikke klikker."""
    for sound in sounds.get(name, []):
        sound.fadeout(fade_ms)
    looping.discard(name)


def is_playing(name):
    for sound in sounds.get(name, []):
        if sound.get_num_channels() > 0:
            return True
    return False


def stop_loops():
    for name in list(looping):
        stop(name)


def pause():
    if pygame.mixer.get_init():
        pygame.mixer.pause()


def unpause():
    if pygame.mixer.get_init():
        pygame.mixer.unpause()
