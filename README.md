# Hard plat Lite

En liten 2D-plattformer i Python og pygame-ce
Spilleren er en brawler med en stor hanske og fire evner, heftig inspirert av doomfist. Kom deg gjennom banen og slå bossen
Bellwarden.

## Kom i gang (Windows)

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py
```

Får du `ModuleNotFoundError: No module named 'pygame'`, har du startet med feil Python. Bruk
`.venv\Scripts\python`, eller velg `.venv` som tolk i VS Code (Ctrl+Shift+P → «Python: Select Interpreter»).
Tok dessverre lang tid før jeg fant ut denne fiksen.

## Kontroller

Musa styrer sikte-krysset. Du kan starte en ny evne midt i en annen; da avbrytes den første
(men ikke Meteor Strike).

| Tast | Handling |
|---|---|
| A / D eller piltaster | Gå |
| Mellomrom / W | Hopp (hold for høyere hopp) |
| Hold J eller høyre mus | Rocket Punch: lad (du kan gå sakte og hoppe imens), slipp for å slå. Fulladet etter 1 s, så kan du holde 3 s til for å sikte |
| Venstre mus eller K | Knokeskudd: hagl rett ut fra knokene på den lille hånda. Sikter mot musa. 4 skudd, fullt igjen etter 0,8 s uten å skyte |
| MB5 (sideknapp på musa) eller L | Nærkampslag med den andre hånda |
| Hold Shift | Seismic Slam: sikt med musa (prikket bue viser hvor du lander), slipp for å slå |
| E | Power Block: trykk for å slå på, trykk igjen for å slå av (går ned av seg selv etter 3 s) |
| Q | Meteor Strike (når måleren er full): A/D for å sikte, Q for å slippe |
| Esc | Pause |
| F1 | Debug-visning (hitbokser, tilstander, FPS) |
| R | Prøv igjen etter tap eller seier |


## Filer

| Fil | Innhold |
|---|---|
| `main.py` | Starter spillet |
| `config.py` | Alle tall og farger |
| `game.py` | `Game`: spill-løkka og tilstandene (meny, spill, pause, seier, tap) |
| `level.py` | `Level`: banen fra `levels/level1.txt` |
| `camera.py` | `Camera` som følger spilleren |
| `parallax.py` | `ParallaxLayer` og `ParallaxBackground` |
| `animation.py` | `SpriteSheet` og `Animation` |
| `timer.py` | `Timer` og `Cooldown` |
| `entity.py` | `Entity`: grunnklassen for alt som beveger seg |
| `player.py` | `Player(Entity)` |
| `abilities.py` | `Ability`, `RocketPunch`, `PowerBlock` |
| `air_abilities.py` | `MeteorStrike`, `damage_in_radius()` |
| `slam.py` | `SeismicSlam` med sikting og `predict_path()` for indikatoren |
| `weapons.py` | Den andre hånda: `HandAttack`, `KnuckleShot`, `Pellet`, `Melee`, `OffHand` |
| `world.py` | `World`: banen, fiendene, effektene og hit-stop samlet |
| `enemies.py` | `Enemy(Entity)`, `Walker`, `Flyer` |
| `boss.py` | `Bellwarden(Enemy)` og `QuakeWave` |
| `effects.py` | `Shockwave`, `Particle`, `ScreenShake`, `Effects` |
| `hud.py` | Masker, evne-ikoner, bossbar, skjermer og debug-overlay |
| `sounds.py` | Lydeffektene: `play("jump")`, tilfeldig versjon, loop og pause |
| `music.py` | Bakgrunnsmusikken: banesporene etter hverandre, boss-musikk i arenaen |
| `menu.py` | `Menu` |
| `tools/benchmark_parallax.py` | FPS-måling av to måter å tegne parallax på |
