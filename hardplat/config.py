"""Alle tall og farger i spillet ligger her.

Grunnen er at man skal kunne justere spillet (fart, skade, farger) uten å lete
gjennom alle filene. Tallene er i piksler og sekunder.
"""

# --- Skjerm ---
SCREEN_W = 960
SCREEN_H = 540
FPS = 60
# Største tidssteg vi tillater. Hvis spillet hakker, ville en stor dt ellers
# flyttet figurene så langt at de kunne gå gjennom vegger.
MAX_DT = 1 / 30
TITLE = "Hard plat Lite"

# --- Bane ---
TILE = 32
LEVEL_FILE = "levels/level1.txt"

# --- Spiller ---
PLAYER_W = 28
PLAYER_H = 60
RUN_SPEED = 300
GRAVITY = 2400
JUMP_SPEED = 770          # gir et hopp på omtrent 120 px
JUMP_CUT = 0.45           # slipper du hopp-knappen tidlig, kuttes farten (kortere hopp)
MAX_FALL_SPEED = 1400
COYOTE_TIME = 0.1         # sekunder du fortsatt kan hoppe etter å ha gått utfor en kant
PLAYER_HP = 150
MASK_HP = 30              # HP per maske i HUD-en (150 / 30 = 5 masker)
INVINCIBLE_TIME = 1.0     # usårbar etter et treff, så man ikke mister alt på en gang
HURT_TIME = 0.25          # hvor lenge man mister kontrollen etter et treff
HIT_FLASH_TIME = 0.08     # hvit blink ved treff

# --- Rocket Punch ---
PUNCH_COOLDOWN = 1.5
PUNCH_MAX_CHARGE = 1.0        # sekunder for full lading
PUNCH_CHARGE_MOVE = 0.1       # gangfart mens man lader (10 % av RUN_SPEED)
PUNCH_AIM_TIME = 3.0          # så lenge man kan holde etter full lading for å sikte
PUNCH_MIN_DIST = 100
PUNCH_MAX_DIST = 300
PUNCH_SPEED = 1100
PUNCH_MIN_DAMAGE = 30
PUNCH_MAX_DAMAGE = 80
PUNCH_MIN_KNOCKBACK = 500
PUNCH_MAX_KNOCKBACK = 1000
PUNCH_END_TIME = 0.15         # liten pause etter slaget
HIT_STOP = 0.06               # spillet fryser litt ved treff, så slaget føles tungt
EMPOWER_MULT = 1.5            # Empowered punch: lengre og sterkere

# --- Den lille hånda: knokeskudd (hagl fra knokene) og nærkamp ---
HAND_BUSY_TIME = 0.2          # samme hånd: etter et skudd eller slag må den andre vente litt
SHOT_COOLDOWN = 0.2           # tid mellom to skudd i samme magasin
SHOT_AMMO = 4                 # skudd før man må lade om
SHOT_RELOAD_TIME = 0.8        # fullt magasin når man ikke har skutt på så lenge
SHOT_PELLETS = 7
SHOT_SPREAD = 0.35         # radianer fra øverste til nederste hagl (ca. 20 grader)
SHOT_SPEED = 1000          # px/s
SHOT_RANGE = 260           # px før haglene forsvinner, så skuddet virker bare på nært hold
SHOT_DAMAGE = 5            # per hagl, altså opptil 35 om alle treffer
SHOT_KNOCKBACK = 150
SHOT_FLASH_TIME = 0.08
MELEE_COOLDOWN = 0.45
MELEE_TIME = 0.12             # hvor lenge slaget kan treffe
MELEE_DAMAGE = 14
MELEE_KNOCKBACK = 350
MELEE_SIZE = (44, 40)         # hitboksen foran spilleren
MELEE_MOUSE_BUTTON = 7        # pygame: 1 venstre, 3 høyre, 4/5 hjul, 6 = MB4, 7 = MB5

# --- Power Block ---
BLOCK_MAX_TIME = 3.0
BLOCK_COOLDOWN = 4.0
BLOCK_FACTOR = 0.25           # treff forfra gir bare 25 % skade
EMPOWER_NEEDED = 100          # blokkert skade som trengs for Empowered punch
BLOCK_INVINCIBLE = 0.4        # kort usårbarhet etter blokk, ellers tikker kontaktskade hver frame

# --- Seismic Slam ---
SLAM_COOLDOWN = 3.0
SLAM_SPEED_X = 800            # fart sidelengs når man sikter rett fram
SLAM_SPEED_Y = 500            # fart opp/ned når man sikter rett opp eller ned
SLAM_HOP = 600                # ekstra fart oppover fra bakken: rett fram gir ca. 400 px og 75 px høyde
SLAM_GRAVITY = 2400           # samme tyngdekraft hele buen, så den blir jevn
SLAM_PREVIEW_STEPS = 120      # hvor mange frames fram sikte-indikatoren regner (2 s)
SLAM_RADIUS = 96
SLAM_DAMAGE = 25
SLAM_LIFT = -520              # fiender løftes opp i lufta
SLAM_PUSH = 250
SLAM_LAND_TIME = 0.2

# --- Meteor Strike ---
ULT_MAX = 300                 # skade du må gjøre før Meteor Strike er klar
METEOR_RISE_TIME = 0.4
METEOR_AIM_TIME = 2.0
METEOR_AIM_SPEED = 520
METEOR_FALL_TIME = 0.18
METEOR_LAND_TIME = 0.3
METEOR_RADIUS = 150
METEOR_MAX_DAMAGE = 100       # i midten
METEOR_MIN_DAMAGE = 40        # i kanten
METEOR_LIFT = -600
METEOR_PUSH = 450
METEOR_COLOR = (255, 150, 40)

# --- Fiender ---
ENEMY_HURT_TIME = 0.25            # fienden stopper opp litt når den blir truffet
CONTACT_KNOCKBACK = (380, -350)   # tilbakeslag på spilleren ved berøring (x, y)
WALKER_HP = 100
WALKER_SIZE = (40, 40)
WALKER_FRAME = (62, 52)
WALKER_ANCHOR = (31, 48)
WALKER_SPEED = 70
WALKER_SIGHT = 260
WALKER_ALERT_TIME = 0.45          # varsel før den stormer, så spilleren rekker å reagere
WALKER_CHARGE_SPEED = 430
WALKER_CHARGE_TIME = 0.9
WALKER_RECOVER_TIME = 0.6
WALKER_DAMAGE = 30
FLYER_HP = 60
FLYER_SIZE = (40, 32)
FLYER_FRAME = (78, 56)
FLYER_CENTER = (39, 30)           # flyeren har ankerpunktet i midten, ikke ved føttene
FLYER_SPEED = 110
FLYER_SIGHT = 420
FLYER_DIVE_RANGE = 260
FLYER_HOVER_HEIGHT = 130          # hvor høyt over spilleren den vil sveve
FLYER_ALERT_TIME = 0.6
FLYER_DIVE_SPEED = 560
FLYER_DIVE_TIME = 0.8
FLYER_RECOVER_TIME = 0.7
FLYER_DAMAGE = 30

# --- Boss: Bellwarden ---
BOSS_HP = 800
BOSS_SIZE = (90, 170)
BOSS_CHARGE_HEIGHT = 96       # lavere hitboks under charge, ellers kan man ikke hoppe over
BOSS_FRAME = (300, 210)
BOSS_ANCHOR = (130, 200)
BOSS_CONTACT_DAMAGE = 20
BOSS_WALK_SPEED = 120
BOSS_WALK_TIME = 1.2
BOSS_IDLE_TIME = 0.7
BOSS_PHASE2_SPEEDUP = 0.75    # i fase 2 blir pauser og varsler 25 % kortere
BOSS_NEAR = 240               # nærmere enn dette: smash, ellers charge
BOSS_SMASH_WINDUP = 0.7
BOSS_SMASH_TIME = 0.15
BOSS_SMASH_RANGE = 230
BOSS_SMASH_HEIGHT = 100      # lavere enn plattformene i arenaen (128 px), så de er trygge
BOSS_SMASH_DAMAGE = 40
BOSS_SMASH_SOUND_LEAD = 0.35  # smellet i boss_smash-lyden kommer så langt ut i lyden
BOSS_RECOVER_TIME = 0.8
BOSS_CHARGE_WINDUP = 0.8
BOSS_CHARGE_SPEED = 560
BOSS_CHARGE_DAMAGE = 35
BOSS_STAGGER_TIME = 2.0       # svimmel etter å ha løpt inn i veggen
BOSS_ROAR_TIME = 1.6
BOSS_QUAKE_WINDUP = 0.9
BOSS_QUAKE_SPEED = 420
BOSS_QUAKE_DAMAGE = 30
BOSS_WAVE_SIZE = (36, 48)
GATE_TRIGGER = 64             # hvor langt inn i arenaen man må før porten lukkes

# --- Lyd ---
SOUND_DIR = "assets/sounds"
SOUND_VOLUME = 0.8            # hovedvolum for alle lydene (0 til 1)
SOUND_CHANNELS = 24           # så mange lyder kan spilles samtidig
# navn: (filer, volum). * i filnavnet betyr flere versjoner som velges tilfeldig.
# Stemmen (melee/, fall/, breath/ og meteor_strike.ogg) er fra IT2/lydeffekter,
# resten (pakke/) er fra «Hard plat lydeffekter (OGG)».
SOUNDS = {
    # Spilleren
    "jump": ("pakke/jump_*.ogg", 0.35),
    "hurt": ("pakke/hit_*.ogg", 0.7),
    "fall": ("fall/fall_*.ogg", 0.6),                 # rop når man faller langt eller i et hull
    "breath": ("breath/breath_0*.ogg", 0.3),         # puster ut når man står stille en stund
    "breath_low_hp": ("breath/breath_loop.ogg", 0.3),  # i loop på siste maske
    "die": ("breath/unknown_2m07.ogg", 0.7),
    # Evnene
    "charge_full": ("pakke/charge_full_*.ogg", 0.5),  # Rocket Punch er fulladet
    "hit": ("pakke/hit_*.ogg", 0.6),                 # Rocket Punch, slam og meteor treffer
    "block_start": ("pakke/block_start_*.ogg", 0.4),
    "block_hit": ("pakke/block_hit_*.ogg", 0.5),
    "empowered": ("pakke/empowered_*.ogg", 0.6),
    "slam_start": ("pakke/slam_start_*.ogg", 0.4),
    "slam_land": ("pakke/slam_land_*.ogg", 0.7),
    "meteor_ready": ("pakke/altar_*.ogg", 0.5),       # ult-måleren er full
    "meteor_voice": ("meteor_strike.ogg", 0.9),
    "meteor_rise": ("pakke/meteor_rise_*.ogg", 0.55),
    "meteor_aim": ("pakke/meteor_aim_*.ogg", 0.4),    # i loop mens man sikter
    "meteor_land": ("pakke/meteor_land_*.ogg", 1.0),
    # Den lille hånda
    "shot": ("pakke/cannon_*.ogg", 0.2),
    "shot_hit": ("pakke/hit_*.ogg", 0.25),
    "melee": ("melee/melee_*.ogg", 0.5),
    "melee_hit": ("pakke/hit_*.ogg", 0.4),
    # Bossen
    "boss_charge": ("pakke/boss_charge_*.ogg", 0.6),
    "boss_smash": ("pakke/boss_smash_*.ogg", 0.85),
    "boss_quake": ("pakke/boss_quake_*.ogg", 0.8),
    "boss_wall": ("pakke/heavy_smash_*.ogg", 0.9),    # løper inn i veggen
    "boss_roar": ("pakke/impact_boom_*.ogg", 0.9),    # fase 2
    "gate": ("pakke/heavy_smash_*.ogg", 0.8),         # porten til arenaen lukkes
    # Bane og meny
    "checkpoint": ("pakke/bench_*.ogg", 0.35),
    "menu_move": ("pakke/menu_move_*.ogg", 0.3),
    "menu_confirm": ("pakke/menu_confirm_*.ogg", 0.4),
}
# Musikken (fra IT2/musikk). Banen veksler mellom sporene, boss-rommet har sitt eget.
MUSIC_DIR = "assets/music"
MUSIC_VOLUME = 0.4
MUSIC_FADE_MS = 1000          # så lenge et spor tones ut og det neste inn
LEVEL_MUSIC = ["glass_mines_1.ogg", "overgrown_cross.ogg"]
BOSS_MUSIC = "boss_fight.ogg"
# Noen spor er mye sterkere enn andre. Glass Mines 1 er ca. 10 dB sterkere enn
# Overgrown Cross, så den spilles på 25 % av MUSIC_VOLUME. Spor som ikke står her: 100 %.
MUSIC_TRACK_VOLUME = {"glass_mines_1.ogg": 0.25}
FALL_YELL_TIME = 1.0          # sekunder i fritt fall før spilleren roper
BREATH_IDLE_TIME = 3.0        # står man stille så lenge, puster spilleren ut
BREATH_PAUSE = 15.0           # minst så lenge mellom to slike pust

# --- Kamera og animasjon ---
CAMERA_SPEED = 6          # hvor fort kameraet tar igjen spilleren (høyere = strammere)
ANIM_FPS = 10             # lav FPS gir den litt hakkete, tegnede følelsen
PLAYER_FRAME = (128, 112) # rammestørrelse i player_*.png (se assets/sprites/SPRITES.md)
PLAYER_ANCHOR = (64, 104) # punktet i rammen der føttene er

# --- Parallax ---
PARALLAX_SEED = 7         # samme seed gir samme bakgrunn hver gang
PARALLAX_WIDTH = 1200     # bredden på hvert lag før det gjentas
PARALLAX_VERTICAL = 0.5   # vertikal parallax er svakere enn horisontal
SKY_DEPTH = 0.0
FAR_DEPTH = 0.2
MID_DEPTH = 0.45
NEAR_DEPTH = 0.7
FRONT_DEPTH = 1.3
FRONT_Y_OFFSET = 8
# Jo lenger bak, jo nærmere tåkefargen (BG_LIGHT).
FAR_COLOR = (38, 48, 94)
MID_COLOR = (25, 32, 64)
NEAR_COLOR = (14, 17, 35)
FRONT_COLOR = (4, 4, 9)
MID_RUIN_COUNT = 5
MID_ROOT_COUNT = 14
NEAR_SHAPE_COUNT = 6
NEAR_ROOT_COUNT = 8
FRONT_GRASS_COUNT = 160

# --- Farger ---
INK = (5, 5, 10)
TILE_COLOR = (9, 10, 19)
EDGE_COLOR = (79, 94, 161)
BG_DARK = (14, 20, 43)
BG_MID = (25, 34, 70)
BG_LIGHT = (45, 56, 107)
GAUNTLET = (196, 86, 60)
SHIELD = (200, 225, 255)
DANGER = (255, 140, 50)
HUD_COLOR = (226, 232, 248)
HUD_EMPTY = (54, 62, 104)
MENU_DIM = (140, 150, 195)    # menyvalg som ikke er markert (HUD_EMPTY var for mørk å lese)
GAUNTLET_HOT = (255, 214, 170)
EMPOWER_COLOR = (170, 90, 255)
