"""TSIS4 - Snake: all constants in one place."""
import os

# ---- grid / window
CELL = 20
COLS, ROWS = 30, 25
HUD_H = 40                              # score bar above the arena
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL + HUD_H

# ---- gameplay
START_SPEED = 8                         # steps per second at level 1
SPEED_STEP = 2                          # added on every new level
FOODS_PER_LEVEL = 3
FOOD_LIFETIME = 5000                    # ms before normal food disappears
POISON_LIFETIME = 8000                  # ms before poison disappears
POWERUP_LIFETIME = 8000                 # ms an uncollected power-up stays
POWERUP_DURATION = 5000                 # ms speed boost / slow motion last
OBSTACLE_START_LEVEL = 3
# (points, color, spawn chance)
FOOD_TYPES = [(1, (220, 30, 30), 60), (2, (255, 150, 0), 30), (3, (200, 0, 255), 10)]
POISON_COLOR = (110, 0, 0)

# ---- files
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
DEFAULT_SETTINGS = {"snake_color": [0, 200, 0], "grid": True, "sound": True, "username": ""}

# ---- PostgreSQL (override with environment variables)
DB_PARAMS = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "snake_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}
