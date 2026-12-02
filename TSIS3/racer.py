"""TSIS3 - Racer gameplay.

The game rules live in `RaceWorld` (pure Python, no drawing), and
`run_game` is the pygame loop that feeds it input and draws it.

Features
* 4 lanes with traffic cars, barriers, oil spills, potholes
* road events: speed bump, nitro strip, moving barrier
* power-ups: Nitro (4 s), Shield (until hit), Repair (instant)
* difficulty scaling with distance, score = coins + distance + bonuses
"""
import array
import math
import random
import sys

# ------------------------------------------------------------------ settings
WIDTH, HEIGHT = 400, 600
LANES = 4
LANE_W = WIDTH // LANES
FPS = 60
PLAYER_Y = HEIGHT - 110

CAR_COLORS = {
    "blue": (30, 120, 255), "red": (230, 50, 50), "green": (40, 180, 70),
    "yellow": (240, 200, 30), "purple": (160, 60, 220),
}
# difficulty -> (spawn interval ms, finish distance m, extra traffic speed)
DIFFICULTY = {
    "easy": (1500, 2000, 0.0),
    "normal": (1150, 3000, 0.6),
    "hard": (900, 4000, 1.2),
}
MIN_SPAWN_MS = 380
NITRO_MS = 4000          # nitro power-up lasts 4 s (task: 3-5 s)
POWERUP_LIFETIME_MS = 7000   # uncollected power-ups disappear
HAZARDS = ("traffic", "barrier", "mbarrier", "pothole", "oil")
COIN_TYPES = [(1, 60), (2, 30), (5, 10)]   # (weight, spawn chance)


# ------------------------------------------------------------------ entities
class Ent:
    """Anything on the road: a rectangle (x, y = top-left) with a kind."""

    SIZES = {
        "player": (40, 70), "traffic": (40, 70), "barrier": (60, 22),
        "mbarrier": (70, 18), "pothole": (34, 26), "oil": (60, 44),
        "bump": (WIDTH, 16), "strip": (LANE_W - 20, 70), "coin": (24, 24),
        "nitro": (30, 30), "shield": (30, 30), "repair": (30, 30),
    }

    def __init__(self, kind, x, y, vy=0.0, vx=0.0, **extra):
        self.kind = kind
        self.w, self.h = self.SIZES[kind]
        self.x, self.y = x, y
        self.vy, self.vx = vy, vx          # extra speed on top of the road
        self.__dict__.update(extra)        # e.g. weight, expires, color

    def overlaps(self, other, pad=0):
        """Rectangle overlap test; `pad` grows this rectangle on all sides."""
        return not (self.x + self.w + pad <= other.x or other.x + other.w + pad <= self.x
                    or self.y + self.h + pad <= other.y or other.y + other.h + pad <= self.y)

    @property
    def lane(self):
        return int((self.x + self.w / 2) // LANE_W)


def lane_x(lane, width):
    """x of the left side of an object of `width` centred in `lane`."""
    return lane * LANE_W + (LANE_W - width) // 2


# --------------------------------------------------------------------- world
class RaceWorld:
    """All game rules. `now` is always a time in milliseconds."""

    def __init__(self, difficulty="normal", now=0, rng=random):
        self.rng = rng
        self.base_ms, self.goal, self.traffic_bonus = DIFFICULTY.get(difficulty, DIFFICULTY["normal"])
        self.player = Ent("player", lane_x(1, 40), PLAYER_Y)
        self.ents = []
        self.distance = 0.0           # metres driven
        self.coins = 0
        self.coin_score = 0
        self.bonus = 0                # points from power-ups / road events
        self.shield = False
        self.nitro_until = 0          # nitro power-up end time
        self.boost_until = 0          # nitro strip end time
        self.slow_until = 0           # oil / pothole / bump end time
        self.slow_factor = 1.0
        self.next_spawn = now + 900
        self.over = False
        self.crashed = False
        self.finished = False
        self.events = []              # sound/effect events for the UI

    # ---- derived values
    @property
    def level(self):
        return 1 + int(self.distance // 500)

    @property
    def score(self):
        return self.coin_score + int(self.distance) // 10 + self.bonus

    def road_speed(self):
        return 6.0 + min(self.distance / 700.0, 4.0)

    def speed_mult(self, now):
        mult = 1.0
        if now < self.nitro_until:
            mult = 1.6
        elif now < self.boost_until:
            mult = 1.4
        if now < self.slow_until:
            mult *= self.slow_factor
        return mult

    def spawn_interval(self):
        return max(MIN_SPAWN_MS, self.base_ms - 70 * (self.level - 1))

    def active_powerup(self, now):
        """(name, seconds_left or None) of the active power-up, or None."""
        if now < self.nitro_until:
            return "Nitro", (self.nitro_until - now) / 1000.0
        if self.shield:
            return "Shield", None
        return None

    # ---- spawning
    def _blocked_lanes(self):
        """Lanes that already have a hazard near the top of the screen."""
        return {e.lane for e in self.ents if e.kind in HAZARDS and e.y < 230}

    def _safe_to_add(self, ent):
        """Never spawn on the player or on top of another object."""
        if ent.overlaps(self.player, pad=160):
            return False
        return not any(ent.overlaps(o, pad=20) for o in self.ents)

    def _spawn_one(self, now):
        r = self.rng
        kinds = ["traffic"] * 40 + ["barrier"] * 12 + ["oil"] * 12 + ["pothole"] * 8 + \
                ["bump"] * 5 + ["strip"] * 6 + ["coin"] * 25 + ["powerup"] * 6
        if self.level >= 2:
            kinds += ["mbarrier"] * 5
        kind = r.choice(kinds)
        lane = r.randrange(LANES)

        if kind == "powerup":
            kind = r.choice(["nitro", "shield", "repair"])
            ent = Ent(kind, lane_x(lane, 30), -40, expires=now + POWERUP_LIFETIME_MS)
        elif kind == "coin":
            weight = r.choices([c[0] for c in COIN_TYPES], weights=[c[1] for c in COIN_TYPES])[0]
            ent = Ent("coin", lane_x(lane, 24), -30, weight=weight)
        elif kind == "bump":
            ent = Ent("bump", 0, -20)
        elif kind == "strip":
            ent = Ent("strip", lane_x(lane, LANE_W - 20), -80)
        elif kind == "mbarrier":
            if any(e.kind == "mbarrier" or (e.kind in HAZARDS and e.y < 230) for e in self.ents):
                return
            ent = Ent("mbarrier", r.choice([0, WIDTH - 70]), -30, vx=r.choice([2.5, 3.5]) * (1 if r.random() < .5 else -1))
        else:
            # hazards: keep at least one lane free so there is always a safe path
            blocked = self._blocked_lanes()
            if lane in blocked or len(blocked) >= LANES - 1:
                return
            extra = r.uniform(1.0, 2.5) + self.traffic_bonus + 0.25 * (self.level - 1) if kind == "traffic" else 0.0
            ent = Ent(kind, lane_x(lane, Ent.SIZES[kind][0]), -90, vy=extra)
        if self._safe_to_add(ent):
            self.ents.append(ent)

    # ---- one frame
    def update(self, direction, now):
        """direction: -1 left, 0 none, +1 right."""
        if self.over:
            return
        self.events = []
        mult = self.speed_mult(now)
        scroll = self.road_speed() * mult
        self.distance += scroll / 10.0

        # player movement
        self.player.x = max(0, min(WIDTH - self.player.w, self.player.x + direction * 6))

        # move everything down with the road
        for e in self.ents:
            e.y += scroll + e.vy
            e.x += e.vx
            if e.kind == "mbarrier" and (e.x < 0 or e.x + e.w > WIDTH):
                e.vx = -e.vx
        self.ents = [e for e in self.ents if e.y < HEIGHT + 60
                     and not (hasattr(e, "expires") and now > e.expires)]

        # collisions
        for e in list(self.ents):
            if not e.overlaps(self.player):
                continue
            k = e.kind
            if k in ("traffic", "barrier", "mbarrier"):
                self._crash(e)
            elif k == "oil":
                self.slow_until, self.slow_factor = now + 2000, 0.55
                self.ents.remove(e)
                self.events.append("slow")
            elif k == "pothole":
                self.slow_until, self.slow_factor = now + 900, 0.5
                self.ents.remove(e)
                self.events.append("slow")
            elif k == "bump":
                self.slow_until, self.slow_factor = now + 800, 0.65
                self.ents.remove(e)
                self.events.append("slow")
            elif k == "strip":
                self.boost_until = now + 2000
                self.bonus += 20
                self.ents.remove(e)
                self.events.append("boost")
            elif k == "coin":
                self.coins += 1
                self.coin_score += e.weight * 10
                self.ents.remove(e)
                self.events.append("coin")
            elif k in ("nitro", "shield", "repair"):
                self._pickup(e, now)
            if self.over:
                break

        # spawning with difficulty scaling (more frequent + 2 at once later)
        if not self.over and now >= self.next_spawn:
            for _ in range(1 + (self.level >= 4 and self.rng.random() < 0.4)):
                self._spawn_one(now)
            self.next_spawn = now + self.spawn_interval()

        # finish line
        if not self.over and self.distance >= self.goal:
            self.finished = self.over = True
            self.bonus += 500
            self.events.append("win")

    def _crash(self, e):
        if self.shield:                    # shield absorbs one collision
            self.shield = False
            self.ents.remove(e)
            self.bonus += 25
            self.events.append("shield_hit")
        else:
            self.crashed = self.over = True
            self.events.append("crash")

    def _pickup(self, e, now):
        """Only one power-up can be active at a time."""
        if self.active_powerup(now):
            return                         # ignore it, it stays on the road
        self.ents.remove(e)
        self.events.append("power")
        if e.kind == "nitro":
            self.nitro_until = now + NITRO_MS
        elif e.kind == "shield":
            self.shield = True
        else:                              # repair: clear the closest hazard ahead
            ahead = [h for h in self.ents if h.kind in HAZARDS and h.y < self.player.y]
            if ahead:
                self.ents.remove(max(ahead, key=lambda h: h.y))
            self.bonus += 50


# ------------------------------------------------------------------- sounds
class Sounds:
    """Tiny generated beeps (no asset files needed). Safe if no audio device."""

    def __init__(self, enabled):
        import pygame
        self.enabled = enabled
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            rate, fmt, channels = pygame.mixer.get_init()
            if fmt != -16:
                return
            for name, freq, ms in (("coin", 880, 70), ("power", 660, 160), ("crash", 120, 350),
                                   ("slow", 200, 120), ("boost", 1000, 150), ("win", 1200, 300)):
                n = int(rate * ms / 1000)
                data = array.array("h")
                for i in range(n):
                    v = int(32767 * 0.25 * math.sin(2 * math.pi * freq * i / rate))
                    data.extend([v] * channels)
                self.sounds[name] = pygame.mixer.Sound(buffer=data.tobytes())
        except Exception:
            self.sounds = {}

    def play(self, event):
        name = {"shield_hit": "crash"}.get(event, event)
        if self.enabled and name in self.sounds:
            self.sounds[name].play()


# ------------------------------------------------------------------ drawing
def draw_road(screen, offset):
    import pygame
    screen.fill((55, 55, 55))
    for lane in range(1, LANES):
        for y in range(-40, HEIGHT, 80):
            pygame.draw.rect(screen, (220, 220, 220), (lane * LANE_W - 3, y + offset, 6, 40))
    pygame.draw.rect(screen, (230, 200, 0), (0, 0, 4, HEIGHT))
    pygame.draw.rect(screen, (230, 200, 0), (WIDTH - 4, 0, 4, HEIGHT))


def draw_ent(screen, e, color=None):
    import pygame
    r = (int(e.x), int(e.y), e.w, e.h)
    k = e.kind
    if k in ("player", "traffic"):
        body = color if k == "player" else (210, 60, 60) if int(e.x) % 2 else (230, 130, 40)
        pygame.draw.rect(screen, body, r, border_radius=8)
        pygame.draw.rect(screen, (190, 225, 255), (r[0] + 6, r[1] + (10 if k == "player" else 44), 28, 16), border_radius=3)
    elif k == "barrier":
        pygame.draw.rect(screen, (240, 240, 240), r)
        for i in range(0, e.w, 20):
            pygame.draw.rect(screen, (220, 40, 40), (r[0] + i, r[1], 10, e.h))
    elif k == "mbarrier":
        pygame.draw.rect(screen, (255, 140, 0), r, border_radius=4)
        pygame.draw.rect(screen, (0, 0, 0), r, 2, border_radius=4)
    elif k == "pothole":
        pygame.draw.ellipse(screen, (20, 20, 20), r)
    elif k == "oil":
        pygame.draw.ellipse(screen, (15, 15, 40), r)
        pygame.draw.ellipse(screen, (80, 60, 140), (r[0] + 10, r[1] + 8, 20, 12))
    elif k == "bump":
        pygame.draw.rect(screen, (200, 180, 0), r)
        for i in range(0, WIDTH, 30):
            pygame.draw.rect(screen, (30, 30, 30), (i, r[1], 15, e.h))
    elif k == "strip":
        pygame.draw.rect(screen, (0, 200, 255), r)
        for i in range(3):
            pygame.draw.polygon(screen, (255, 255, 255), [(r[0] + 15, r[1] + 10 + i * 20), (r[0] + e.w // 2, r[1] + 20 * i),
                                                          (r[0] + e.w - 15, r[1] + 10 + i * 20)], 2)
    elif k == "coin":
        c = {1: (205, 127, 50), 2: (200, 200, 215), 5: (255, 215, 0)}[e.weight]
        pygame.draw.circle(screen, c, (r[0] + 12, r[1] + 12), 12)
        pygame.draw.circle(screen, (60, 40, 0), (r[0] + 12, r[1] + 12), 12, 2)
    else:   # power-ups
        c = {"nitro": (255, 120, 0), "shield": (60, 140, 255), "repair": (60, 200, 90)}[k]
        pygame.draw.circle(screen, c, (r[0] + 15, r[1] + 15), 15)
        pygame.draw.circle(screen, (255, 255, 255), (r[0] + 15, r[1] + 15), 15, 2)
        letter = {"nitro": "N", "shield": "S", "repair": "R"}[k]
        f = pygame.font.SysFont("Verdana", 16, bold=True)
        img = f.render(letter, True, (255, 255, 255))
        screen.blit(img, img.get_rect(center=(r[0] + 15, r[1] + 15)))


def draw_hud(screen, world, username, now, fonts):
    import pygame
    small, med = fonts
    screen.blit(med.render(f"{username}", True, (255, 255, 255)), (8, 6))
    s = med.render(f"Score {world.score}", True, (255, 255, 0))
    screen.blit(s, (WIDTH - s.get_width() - 8, 6))
    screen.blit(small.render(f"Coins {world.coins}   Level {world.level}", True, (255, 255, 255)), (8, 32))
    # distance meter + remaining distance
    done = min(world.distance, world.goal)
    remaining = max(0, int(world.goal - world.distance))
    pygame.draw.rect(screen, (30, 30, 30), (8, 58, WIDTH - 16, 10))
    pygame.draw.rect(screen, (60, 220, 90), (8, 58, int((WIDTH - 16) * done / world.goal), 10))
    pygame.draw.rect(screen, (255, 255, 255), (8, 58, WIDTH - 16, 10), 1)
    screen.blit(small.render(f"{int(world.distance)} m driven  |  {remaining} m to finish", True, (255, 255, 255)), (8, 72))
    # active power-up and time left
    active = world.active_powerup(now)
    if active:
        name, left = active
        text = f"{name}: until hit" if left is None else f"{name}: {left:.1f}s"
        img = med.render(text, True, (255, 255, 255))
        box = pygame.Rect(8, HEIGHT - 34, img.get_width() + 16, 28)
        pygame.draw.rect(screen, (20, 20, 20), box, border_radius=6)
        pygame.draw.rect(screen, (255, 200, 0), box, 2, border_radius=6)
        screen.blit(img, (box.x + 8, box.y + 3))
    if now < world.slow_until:
        screen.blit(small.render("SLOWED!", True, (255, 120, 120)), (WIDTH - 90, HEIGHT - 28))
    elif now < world.boost_until or now < world.nitro_until:
        screen.blit(small.render("BOOST!", True, (120, 255, 255)), (WIDTH - 80, HEIGHT - 28))


# ------------------------------------------------------------------ main loop
def run_game(screen, settings, username):
    """Play one race. Returns {'score', 'distance', 'coins', 'finished'}."""
    import pygame
    clock = pygame.time.Clock()
    fonts = (pygame.font.SysFont("Verdana", 13), pygame.font.SysFont("Verdana", 18, bold=True))
    sounds = Sounds(settings.get("sound", True))
    color = CAR_COLORS.get(settings.get("car_color"), CAR_COLORS["blue"])
    world = RaceWorld(settings.get("difficulty", "normal"), pygame.time.get_ticks())
    offset = 0

    while not world.over:
        now = pygame.time.get_ticks()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                world.over = True          # leave the race early
        keys = pygame.key.get_pressed()
        direction = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        world.update(direction, now)
        for ev in world.events:
            sounds.play(ev)

        offset = (offset + world.road_speed() * world.speed_mult(now)) % 80
        draw_road(screen, offset)
        for e in world.ents:
            draw_ent(screen, e)
        draw_ent(screen, world.player, color)
        if world.shield:
            pygame.draw.ellipse(screen, (80, 160, 255), (world.player.x - 8, world.player.y - 8, 56, 86), 3)
        draw_hud(screen, world, username, now, fonts)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.time.wait(400)
    return {"score": world.score, "distance": int(world.distance),
            "coins": world.coins, "finished": world.finished}
