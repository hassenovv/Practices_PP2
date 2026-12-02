"""TSIS4 - Snake: entry point and the four screens.

Run:  python main.py      (needs: pip install pygame psycopg2-binary)
"""
import json
import sys

import pygame

import config as C
import db
import game

BG = (22, 26, 38)
WHITE, GRAY, YELLOW, RED = (255, 255, 255), (150, 150, 165), (255, 215, 0), (255, 110, 110)
COLOR_PRESETS = [(0, 200, 0), (0, 150, 255), (255, 80, 80), (255, 200, 0), (200, 80, 255), (255, 255, 255)]


# ------------------------------------------------------------------ settings
def load_settings():
    """Read settings.json (defaults for anything missing or broken)."""
    settings = dict(C.DEFAULT_SETTINGS)
    try:
        with open(C.SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for key in settings:
            if key in data:
                settings[key] = data[key]
    except (OSError, ValueError, TypeError):
        pass
    col = settings["snake_color"]
    if not (isinstance(col, list) and len(col) == 3 and all(isinstance(c, int) for c in col)):
        settings["snake_color"] = list(C.DEFAULT_SETTINGS["snake_color"])
    settings["snake_color"] = [max(0, min(255, c)) for c in settings["snake_color"]]
    return settings


def save_settings(settings):
    with open(C.SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


# ------------------------------------------------------------------- widgets
class Button:
    def __init__(self, text, center, size=(200, 40)):
        self.text, self.rect = text, pygame.Rect(0, 0, *size)
        self.rect.center = center

    def draw(self, screen, font):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(screen, (70, 120, 200) if hover else (45, 75, 135), self.rect, border_radius=8)
        pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=8)
        img = font.render(self.text, True, WHITE)
        screen.blit(img, img.get_rect(center=self.rect.center))

    def clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)


def fonts():
    return (pygame.font.SysFont("Verdana", 36, bold=True), pygame.font.SysFont("Verdana", 18),
            pygame.font.SysFont("Verdana", 14))


def title(screen, text, y):
    img = fonts()[0].render(text, True, YELLOW)
    screen.blit(img, img.get_rect(center=(C.WIDTH // 2, y)))


def quit_all():
    pygame.quit()
    sys.exit()


# ------------------------------------------------------------------- screens
def main_menu(screen, settings):
    """Username entry + Play / Leaderboard / Settings / Quit."""
    clock = pygame.time.Clock()
    _, font, small = fonts()
    name = settings.get("username", "")
    cx = C.WIDTH // 2
    buttons = {"play": Button("Play", (cx, 270)), "leaderboard": Button("Leaderboard", (cx, 325)),
               "settings": Button("Settings", (cx, 380)), "quit": Button("Quit", (cx, 435))}
    warn = ""
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_all()
            if event.type == pygame.KEYDOWN:         # typing the username
                if event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if name.strip():
                        settings["username"] = name.strip()
                        return "play"
                    warn = "Enter a username first"
                elif event.unicode and event.unicode.isprintable() and len(name) < 16:
                    name += event.unicode
            for key, b in buttons.items():
                if b.clicked(event):
                    if key == "play" and not name.strip():
                        warn = "Enter a username first"
                        continue
                    settings["username"] = name.strip()
                    return key
        screen.fill(BG)
        title(screen, "SNAKE", 90)
        screen.blit(small.render("Username:", True, GRAY), (cx - 130, 150))
        box = pygame.Rect(cx - 130, 172, 260, 40)
        pygame.draw.rect(screen, (240, 240, 240), box, border_radius=6)
        cursor = "|" if pygame.time.get_ticks() // 500 % 2 == 0 else ""
        screen.blit(font.render(name + cursor, True, (0, 0, 0)), (box.x + 10, box.y + 8))
        if warn:
            screen.blit(small.render(warn, True, RED), (cx - 130, 218))
        for b in buttons.values():
            b.draw(screen, font)
        pygame.display.flip()
        clock.tick(60)


def leaderboard_screen(screen):
    """Top 10 from PostgreSQL: rank, username, score, level, date."""
    clock = pygame.time.Clock()
    _, font, small = fonts()
    rows = db.top10()
    error = db.last_error
    back = Button("Back", (C.WIDTH // 2, C.HEIGHT - 40), (160, 38))
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_all()
            if back.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return
        screen.fill(BG)
        title(screen, "Top 10", 45)
        cols = [40, 100, 290, 380, 460]
        for x, h in zip(cols, ["#", "Username", "Score", "Level", "Date"]):
            screen.blit(small.render(h, True, YELLOW), (x, 95))
        if error:
            screen.blit(small.render("Database unavailable:", True, RED), (40, 150))
            screen.blit(small.render(error[:70], True, GRAY), (40, 175))
        elif not rows:
            screen.blit(font.render("No scores yet", True, GRAY), (40, 150))
        for i, (user, score, level, played) in enumerate(rows):
            y = 125 + i * 31
            vals = [str(i + 1), user[:16], str(score), str(level), played.strftime("%Y-%m-%d")]
            for x, v in zip(cols, vals):
                screen.blit(small.render(v, True, WHITE), (x, y))
        back.draw(screen, font)
        pygame.display.flip()
        clock.tick(60)


def settings_screen(screen, settings):
    """Grid / sound toggles and snake colour (presets or R, G, B steppers)."""
    clock = pygame.time.Clock()
    _, font, small = fonts()
    cx = C.WIDTH // 2
    b_grid = Button("", (cx, 140), (280, 38))
    b_sound = Button("", (cx, 190), (280, 38))
    b_save = Button("Save & Back", (cx, C.HEIGHT - 45), (220, 40))
    presets = [pygame.Rect(cx - 150 + i * 52, 255, 44, 30) for i in range(len(COLOR_PRESETS))]
    minus = [Button("-", (cx - 70, 330 + i * 45), (36, 32)) for i in range(3)]
    plus = [Button("+", (cx + 70, 330 + i * 45), (36, 32)) for i in range(3)]
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_all()
            if b_grid.clicked(event):
                settings["grid"] = not settings["grid"]
            elif b_sound.clicked(event):
                settings["sound"] = not settings["sound"]
            elif b_save.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                save_settings(settings)                      # saved when leaving the screen
                return
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, col in zip(presets, COLOR_PRESETS):
                    if rect.collidepoint(event.pos):
                        settings["snake_color"] = list(col)
                for i in range(3):
                    if minus[i].clicked(event):
                        settings["snake_color"][i] = max(0, settings["snake_color"][i] - 15)
                    if plus[i].clicked(event):
                        settings["snake_color"][i] = min(255, settings["snake_color"][i] + 15)
        b_grid.text = f"Grid overlay: {'ON' if settings['grid'] else 'OFF'}"
        b_sound.text = f"Sound: {'ON' if settings['sound'] else 'OFF'}"
        screen.fill(BG)
        title(screen, "Settings", 55)
        for b in (b_grid, b_sound, b_save):
            b.draw(screen, font)
        screen.blit(small.render("Snake color (presets or R/G/B):", True, GRAY), (cx - 150, 228))
        for rect, col in zip(presets, COLOR_PRESETS):
            pygame.draw.rect(screen, col, rect, border_radius=4)
            pygame.draw.rect(screen, WHITE, rect, 3 if list(col) == settings["snake_color"] else 1, border_radius=4)
        for i, label in enumerate("RGB"):
            screen.blit(font.render(f"{label}: {settings['snake_color'][i]}", True, WHITE), (cx - 55, 320 + i * 45))
            minus[i].draw(screen, font)
            plus[i].draw(screen, font)
        pygame.draw.rect(screen, tuple(settings["snake_color"]), (cx + 120, 345, 90, 60), border_radius=8)
        pygame.display.flip()
        clock.tick(60)


def game_over_screen(screen, result, best, saved):
    """Final score, level and personal best. Returns "retry" or "menu"."""
    clock = pygame.time.Clock()
    _, font, small = fonts()
    cx = C.WIDTH // 2
    retry, menu = Button("Retry", (cx, 380)), Button("Main Menu", (cx, 435))
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_all()
            if retry.clicked(event):
                return "retry"
            if menu.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return "menu"
        screen.fill(BG)
        title(screen, "GAME OVER", 85)
        lines = [f"Score: {result['score']}", f"Level reached: {result['level']}",
                 f"Personal best: {'n/a' if best is None else best}"]
        for i, line in enumerate(lines):
            img = font.render(line, True, WHITE)
            screen.blit(img, img.get_rect(center=(cx, 170 + i * 42)))
        if not saved:
            img = small.render("Result NOT saved - database unavailable", True, RED)
            screen.blit(img, img.get_rect(center=(cx, 310)))
        retry.draw(screen, font)
        menu.draw(screen, font)
        pygame.display.flip()
        clock.tick(60)


# ---------------------------------------------------------------------- main
def main():
    pygame.init()
    screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT))
    pygame.display.set_caption("Snake - TSIS4")
    settings = load_settings()                  # applied immediately at startup
    db.init_db()                                # create tables if needed (ignored if DB is down)

    while True:
        choice = main_menu(screen, settings)
        if choice == "quit":
            break
        if choice == "leaderboard":
            leaderboard_screen(screen)
        elif choice == "settings":
            settings_screen(screen, settings)
        elif choice == "play":
            save_settings(settings)             # remember the username
            name = settings["username"]
            while True:                         # Retry loop
                best = db.personal_best(name)   # personal best shown during the game
                result = game.run_game(screen, settings, name, best)
                saved = db.save_result(name, result["score"], result["level"])
                new_best = db.personal_best(name) if saved else None
                if game_over_screen(screen, result, new_best, saved) != "retry":
                    break
    pygame.quit()


if __name__ == "__main__":
    main()
