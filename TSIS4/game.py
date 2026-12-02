"""TSIS4 - Snake gameplay.

`SnakeGame` holds all rules (pure Python, time is passed in as `now` in
milliseconds). `run_game` is the pygame loop that draws it.

Features: poison food, 3 timed power-ups (speed boost, slow motion,
shield), obstacle blocks from level 3, weighted/timed food, levels.
"""
import array
import math
import random
import sys

import config as C

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class SnakeGame:
    def __init__(self, now=0, rng=random):
        self.rng = rng
        self.walls = self._build_walls()
        self.obstacles = set()
        cx, cy = C.COLS // 2, C.ROWS // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]     # head first
        self.direction = self.next_dir = (1, 0)
        self.score, self.level, self.eaten = 0, 1, 0
        self.over = False
        self.events = []                    # "eat", "poison", "power", "shield", "over"
        self.food = self.poison = self.powerup = None
        self.effect = None                  # ("speed" | "slow", end time)
        self.shield = False
        self.next_poison = now + rng.randint(4000, 8000)
        self.next_powerup = now + rng.randint(5000, 9000)
        self._spawn_food(now)

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _build_walls():
        walls = set()
        for x in range(C.COLS):
            walls |= {(x, 0), (x, C.ROWS - 1)}
        for y in range(C.ROWS):
            walls |= {(0, y), (C.COLS - 1, y)}
        return walls

    def _occupied(self):
        """Every cell something already uses."""
        cells = set(self.walls) | self.obstacles | set(self.snake)
        for item in (self.food, self.poison, self.powerup):
            if item:
                cells.add(item["pos"])
        return cells

    def _free_cell(self, extra=()):
        """Random cell not on a wall, obstacle, snake, food, poison or power-up."""
        taken = self._occupied() | set(extra)
        free = [(x, y) for x in range(C.COLS) for y in range(C.ROWS) if (x, y) not in taken]
        return self.rng.choice(free) if free else None

    def _spawn_food(self, now):
        weight, color, _ = self.rng.choices(C.FOOD_TYPES, weights=[t[2] for t in C.FOOD_TYPES])[0]
        pos = self._free_cell()
        self.food = {"pos": pos, "weight": weight, "color": color, "born": now} if pos else None

    def _spawn_poison(self, now):
        pos = self._free_cell()
        self.poison = {"pos": pos, "born": now} if pos else None

    def _spawn_powerup(self, now):
        pos = self._free_cell()
        if pos:
            self.powerup = {"pos": pos, "kind": self.rng.choice(["speed", "slow", "shield"]), "born": now}

    def speed(self, now):
        """Steps per second for the current level and active effect."""
        base = C.START_SPEED + (self.level - 1) * C.SPEED_STEP
        if self.effect and now < self.effect[1]:
            return base + 5 if self.effect[0] == "speed" else max(3, base - 4)
        return base

    def active_effect(self, now):
        """(label, seconds_left or None) shown on the HUD, or None."""
        if self.effect and now < self.effect[1]:
            name = "Speed boost" if self.effect[0] == "speed" else "Slow motion"
            return name, (self.effect[1] - now) / 1000.0
        if self.shield:
            return "Shield", None
        return None

    def set_direction(self, d):
        """Ignore a 180-degree turn into the snake's own body."""
        if (d[0] + self.direction[0], d[1] + self.direction[1]) != (0, 0):
            self.next_dir = d

    # ---------------------------------------------------------- obstacles
    def _make_obstacles(self):
        """New random blocks that never trap or surround the snake."""
        hx, hy = self.snake[0]
        keep_clear = {(x, y) for x in range(hx - 4, hx + 5) for y in range(hy - 4, hy + 5)}
        keep_clear |= set(self.snake)
        for item in (self.food, self.poison, self.powerup):
            if item:
                keep_clear.add(item["pos"])
        target = min(3 + 2 * (self.level - C.OBSTACLE_START_LEVEL), 14)   # number of blocks
        for count in range(target, -1, -1):             # fewer blocks if no valid layout
            for _ in range(30):
                blocks = set()
                for _ in range(count):
                    x = self.rng.randint(2, C.COLS - 3)
                    y = self.rng.randint(2, C.ROWS - 3)
                    dx, dy = self.rng.choice([(1, 0), (0, 1)])
                    for i in range(self.rng.randint(1, 3)):
                        cell = (x + dx * i, y + dy * i)
                        if cell not in self.walls and cell not in keep_clear:
                            blocks.add(cell)
                if self._arena_connected(blocks):
                    self.obstacles = blocks
                    return
        self.obstacles = set()

    def _arena_connected(self, blocks):
        """True if every free cell can still be reached from the head
        (so blocks can't create closed pockets or box the snake in)."""
        free = {(x, y) for x in range(C.COLS) for y in range(C.ROWS)} - self.walls - blocks
        stack, seen = [self.snake[0]], {self.snake[0]}
        while stack:
            x, y = stack.pop()
            for dx, dy in DIRS.values():
                n = (x + dx, y + dy)
                if n in free and n not in seen:
                    seen.add(n)
                    stack.append(n)
        return len(seen) == len(free)

    # ----------------------------------------------------------- one step
    def _blocked(self, cell, growing):
        body = self.snake if growing else self.snake[:-1]   # the tail moves away
        return cell in self.walls or cell in self.obstacles or cell in body

    def step(self, now):
        """Move the snake one cell and apply every rule."""
        if self.over:
            return
        self.events = []
        self.direction = self.next_dir
        hx, hy = self.snake[0]
        head = (hx + self.direction[0], hy + self.direction[1])
        growing = bool(self.food and head == self.food["pos"])

        if self._blocked(head, growing):
            if self.shield:                      # shield ignores this collision once
                self.shield = False
                self.events.append("shield")
                head = self._escape(hx, hy)
                if head is None:
                    self._end()
                    return
                growing = bool(self.food and head == self.food["pos"])
            else:
                self._end()
                return

        self.snake.insert(0, head)

        if growing:                              # normal food: grow + points
            self.score += self.food["weight"]
            self.eaten += 1
            self.events.append("eat")
            self._spawn_food(now)
            if self.eaten % C.FOODS_PER_LEVEL == 0:
                self.level += 1
                if self.level >= C.OBSTACLE_START_LEVEL:
                    self._make_obstacles()
        elif self.poison and head == self.poison["pos"]:
            self.poison = None                   # poison: shorten by 2 segments
            self.events.append("poison")
            self.snake = self.snake[:max(0, len(self.snake) - 3)]   # -1 normal move, -2 poison
            self.next_poison = now + self.rng.randint(5000, 10000)
            if len(self.snake) <= 1:
                self._end()
                return
        else:
            self.snake.pop()

        if self.powerup and head == self.powerup["pos"]:
            kind = self.powerup["kind"]
            self.powerup = None
            self.events.append("power")
            self.next_powerup = now + self.rng.randint(5000, 10000)
            if kind == "shield":
                self.shield = True
            else:
                self.effect = (kind, now + C.POWERUP_DURATION)

    def _escape(self, hx, hy):
        """After a shielded hit: turn to the first safe side (or None)."""
        dx, dy = self.direction
        for d in [(dy, dx), (-dy, -dx), (dx, dy)]:      # left/right turn, then straight
            if d == (0, 0):
                continue
            cell = (hx + d[0], hy + d[1])
            if not self._blocked(cell, bool(self.food and cell == self.food["pos"])):
                self.direction = self.next_dir = d
                return cell
        return None

    def _end(self):
        self.over = True
        self.events.append("over")

    # ------------------------------------------------------------- timers
    def update_timers(self, now):
        """Despawn / spawn food, poison, power-ups and end effects."""
        if self.food and now - self.food["born"] > C.FOOD_LIFETIME:
            self._spawn_food(now)
        if self.poison and now - self.poison["born"] > C.POISON_LIFETIME:
            self.poison = None
            self.next_poison = now + self.rng.randint(5000, 10000)
        if not self.poison and now >= self.next_poison:
            self._spawn_poison(now)
        if self.powerup and now - self.powerup["born"] > C.POWERUP_LIFETIME:
            self.powerup = None                  # not collected within 8 s
            self.next_powerup = now + self.rng.randint(5000, 10000)
        if not self.powerup and now >= self.next_powerup:   # only one on the field
            self._spawn_powerup(now)
        if self.effect and now >= self.effect[1]:
            self.effect = None


# ------------------------------------------------------------------- sounds
class Sounds:
    """Small generated beeps; silent if sound is off or no audio device."""

    def __init__(self, enabled):
        import pygame
        self.enabled, self.sounds = enabled, {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            rate, fmt, channels = pygame.mixer.get_init()
            if fmt != -16:
                return
            for name, freq, ms in (("eat", 700, 70), ("poison", 150, 200), ("power", 1000, 150),
                                   ("shield", 400, 150), ("over", 100, 400)):
                data = array.array("h")
                for i in range(int(rate * ms / 1000)):
                    data.extend([int(32767 * 0.25 * math.sin(2 * math.pi * freq * i / rate))] * channels)
                self.sounds[name] = pygame.mixer.Sound(buffer=data.tobytes())
        except Exception:
            self.sounds = {}

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()


# ------------------------------------------------------------------ drawing
POWER_STYLE = {"speed": ((255, 140, 0), "F"), "slow": ((70, 130, 255), "S"), "shield": ((0, 220, 220), "O")}


def _cell_rect(pos):
    return (pos[0] * C.CELL, C.HUD_H + pos[1] * C.CELL, C.CELL - 1, C.CELL - 1)


def draw(screen, g, settings, username, best, now, fonts):
    import pygame
    font, small = fonts
    screen.fill((0, 0, 0))
    if settings.get("grid"):                                  # optional grid overlay
        for x in range(0, C.WIDTH, C.CELL):
            pygame.draw.line(screen, (30, 30, 30), (x, C.HUD_H), (x, C.HEIGHT))
        for y in range(C.HUD_H, C.HEIGHT, C.CELL):
            pygame.draw.line(screen, (30, 30, 30), (0, y), (C.WIDTH, y))
    for w in g.walls:
        pygame.draw.rect(screen, (90, 90, 90), _cell_rect(w))
    for o in g.obstacles:
        pygame.draw.rect(screen, (150, 90, 40), _cell_rect(o))
        pygame.draw.rect(screen, (90, 50, 20), _cell_rect(o), 2)
    if g.food:
        pygame.draw.rect(screen, g.food["color"], _cell_rect(g.food["pos"]))
        left = max(0.0, 1 - (now - g.food["born"]) / C.FOOD_LIFETIME)   # food timer bar (HUD bottom)
    if g.poison:
        r = pygame.Rect(_cell_rect(g.poison["pos"]))
        pygame.draw.rect(screen, C.POISON_COLOR, r)
        pygame.draw.line(screen, (255, 255, 255), r.topleft, r.bottomright, 2)
        pygame.draw.line(screen, (255, 255, 255), r.topright, r.bottomleft, 2)
    if g.powerup:
        color, letter = POWER_STYLE[g.powerup["kind"]]
        r = pygame.Rect(_cell_rect(g.powerup["pos"]))
        pygame.draw.circle(screen, color, r.center, C.CELL // 2)
        pygame.draw.circle(screen, (255, 255, 255), r.center, C.CELL // 2, 2)
        img = small.render(letter, True, (0, 0, 0))
        screen.blit(img, img.get_rect(center=r.center))
    body = tuple(settings.get("snake_color", (0, 200, 0)))
    dark = tuple(int(c * 0.65) for c in body)
    for i, seg in enumerate(g.snake):
        pygame.draw.rect(screen, dark if i == 0 else body, _cell_rect(seg))
    if g.shield:                                              # ring around the head
        pygame.draw.rect(screen, (0, 220, 220), pygame.Rect(_cell_rect(g.snake[0])).inflate(6, 6), 2)

    # HUD bar
    pygame.draw.rect(screen, (20, 20, 35), (0, 0, C.WIDTH, C.HUD_H))
    if g.food:
        pygame.draw.rect(screen, g.food["color"], (8, C.HUD_H - 6, int(150 * left), 4))
    best_txt = "n/a" if best is None else str(max(best, g.score))
    screen.blit(font.render(f"{username}  Score {g.score}  Level {g.level}  Best {best_txt}", True, (255, 255, 255)), (8, 10))
    active = g.active_effect(now)
    if active:
        label, left = active
        txt = f"{label}: until hit" if left is None else f"{label}: {left:.1f}s"
        img = font.render(txt, True, (0, 255, 255))
        screen.blit(img, (C.WIDTH - img.get_width() - 8, 10))


def run_game(screen, settings, username, best):
    """Play one game. Returns {'score': int, 'level': int}."""
    import pygame
    clock = pygame.time.Clock()
    fonts = (pygame.font.SysFont("Verdana", 15), pygame.font.SysFont("Verdana", 12, bold=True))
    sounds = Sounds(settings.get("sound", True))
    g = SnakeGame(pygame.time.get_ticks())
    keymap = {pygame.K_UP: "up", pygame.K_w: "up", pygame.K_DOWN: "down", pygame.K_s: "down",
              pygame.K_LEFT: "left", pygame.K_a: "left", pygame.K_RIGHT: "right", pygame.K_d: "right"}
    last_step = pygame.time.get_ticks()

    while not g.over:
        now = pygame.time.get_ticks()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    g.over = True
                elif event.key in keymap:
                    g.set_direction(DIRS[keymap[event.key]])
        if now - last_step >= 1000 / g.speed(now):            # move at the current speed
            last_step = now
            g.step(now)
            for ev in g.events:
                sounds.play(ev)
        g.update_timers(now)
        draw(screen, g, settings, username, best, now, fonts)
        pygame.display.flip()
        clock.tick(60)

    pygame.time.wait(500)
    return {"score": g.score, "level": g.level}
