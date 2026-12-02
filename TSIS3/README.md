# TSIS3 - Racer

Run: `pip install pygame` then `python main.py`

* `main.py` - program flow (menu -> name -> race -> game over)
* `racer.py` - game rules (`RaceWorld`), drawing, sounds, `run_game`
* `ui.py` - Main Menu, Settings, Leaderboard, Game Over, username entry
* `persistence.py` - `settings.json` and `leaderboard.json`

Controls: Left/Right (or A/D), Esc ends the race.
Power-ups: N = Nitro (4 s), S = Shield (until hit), R = Repair (clears the closest hazard ahead, +50).
