"""TSIS3 - Pygame screens (no external UI library).

Every screen is a function with its own small loop. It returns a string
telling main.py what to do next ("play", "menu", "retry", ...).
"""
import sys

import pygame

import persistence
from racer import CAR_COLORS, WIDTH, HEIGHT

BG = (25, 28, 40)
WHITE, GRAY, YELLOW = (255, 255, 255), (150, 150, 160), (255, 215, 0)


class Button:
    """A clickable rectangle with a text label."""

    def __init__(self, text, center, size=(220, 44)):
        self.text = text
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center

    def draw(self, screen, font):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(screen, (70, 110, 200) if hover else (50, 70, 130), self.rect, border_radius=8)
        pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=8)
        img = font.render(self.text, True, WHITE)
        screen.blit(img, img.get_rect(center=self.rect.center))

    def clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)


def _fonts():
    return (pygame.font.SysFont("Verdana", 32, bold=True),
            pygame.font.SysFont("Verdana", 18),
            pygame.font.SysFont("Verdana", 14))


def _quit():
    pygame.quit()
    sys.exit()


def _title(screen, text, y=60):
    big = _fonts()[0]
    img = big.render(text, True, YELLOW)
    screen.blit(img, img.get_rect(center=(WIDTH // 2, y)))


def main_menu(screen):
    """Returns "play", "leaderboard", "settings" or "quit"."""
    clock = pygame.time.Clock()
    _, font, _ = _fonts()
    buttons = {name: Button(label, (WIDTH // 2, 230 + i * 70))
               for i, (name, label) in enumerate([("play", "Play"), ("leaderboard", "Leaderboard"),
                                                  ("settings", "Settings"), ("quit", "Quit")])}
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _quit()
            for name, b in buttons.items():
                if b.clicked(event):
                    return name
        screen.fill(BG)
        _title(screen, "RACER", 110)
        for b in buttons.values():
            b.draw(screen, font)
        pygame.display.flip()
        clock.tick(60)


def name_entry(screen, default=""):
    """Ask for a username before the race. Returns the name or None (Esc)."""
    clock = pygame.time.Clock()
    _, font, small = _fonts()
    name = default
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _quit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return None
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and name.strip():
                    return name.strip()
                if event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif event.unicode.isprintable() and event.unicode and len(name) < 12:
                    name += event.unicode
        screen.fill(BG)
        _title(screen, "Enter your name", 150)
        box = pygame.Rect(0, 0, 260, 46)
        box.center = (WIDTH // 2, 260)
        pygame.draw.rect(screen, (240, 240, 240), box, border_radius=6)
        txt = font.render(name + ("|" if pygame.time.get_ticks() // 500 % 2 == 0 else ""), True, (0, 0, 0))
        screen.blit(txt, (box.x + 10, box.y + 10))
        hint = small.render("Enter - start    Esc - back", True, GRAY)
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 320)))
        pygame.display.flip()
        clock.tick(60)


def settings_screen(screen, settings):
    """Toggle sound, pick car colour and difficulty. Saved on every change."""
    clock = pygame.time.Clock()
    _, font, small = _fonts()
    b_sound = Button("", (WIDTH // 2, 190), (300, 44))
    b_color = Button("", (WIDTH // 2, 270), (300, 44))
    b_diff = Button("", (WIDTH // 2, 350), (300, 44))
    b_back = Button("Back", (WIDTH // 2, 470))
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _quit()
            if b_sound.clicked(event):
                settings["sound"] = not settings["sound"]
            elif b_color.clicked(event):
                names = persistence.CAR_COLOR_NAMES
                settings["car_color"] = names[(names.index(settings["car_color"]) + 1) % len(names)]
            elif b_diff.clicked(event):
                d = persistence.DIFFICULTIES
                settings["difficulty"] = d[(d.index(settings["difficulty"]) + 1) % len(d)]
            elif b_back.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                persistence.save_settings(settings)
                return
            else:
                continue
            persistence.save_settings(settings)       # apply + save immediately

        b_sound.text = f"Sound: {'ON' if settings['sound'] else 'OFF'}"
        b_color.text = f"Car color: {settings['car_color']}"
        b_diff.text = f"Difficulty: {settings['difficulty']}"
        screen.fill(BG)
        _title(screen, "Settings", 80)
        for b in (b_sound, b_color, b_diff, b_back):
            b.draw(screen, font)
        pygame.draw.rect(screen, CAR_COLORS[settings["car_color"]], (WIDTH // 2 + 175, 252, 30, 36), border_radius=6)
        hint = small.render("Click an option to change it", True, GRAY)
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 410)))
        pygame.display.flip()
        clock.tick(60)


def leaderboard_screen(screen):
    """Show the saved top 10 with a Back button."""
    clock = pygame.time.Clock()
    _, font, small = _fonts()
    back = Button("Back", (WIDTH // 2, HEIGHT - 50), (160, 40))
    board = persistence.load_leaderboard()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _quit()
            if back.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return
        screen.fill(BG)
        _title(screen, "Top 10", 45)
        header = small.render(f"{'#':<3}{'Name':<13}{'Score':>7}{'Dist':>8}", True, YELLOW)
        screen.blit(header, (40, 95))
        if not board:
            screen.blit(font.render("No scores yet", True, GRAY), (110, 200))
        for i, e in enumerate(board):
            row = small.render(f"{i + 1:<3}{e['name'][:12]:<13}{e['score']:>7}{str(e['distance']) + 'm':>8}", True, WHITE)
            screen.blit(row, (40, 128 + i * 36))
        back.draw(screen, font)
        pygame.display.flip()
        clock.tick(60)


def game_over_screen(screen, result):
    """Show the result. Returns "retry" or "menu"."""
    clock = pygame.time.Clock()
    _, font, small = _fonts()
    retry = Button("Retry", (WIDTH // 2, 430))
    menu = Button("Main Menu", (WIDTH // 2, 490))
    title = "FINISH!" if result["finished"] else "GAME OVER"
    lines = [f"Score: {result['score']}", f"Distance: {result['distance']} m", f"Coins: {result['coins']}"]
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _quit()
            if retry.clicked(event):
                return "retry"
            if menu.clicked(event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return "menu"
        screen.fill(BG)
        _title(screen, title, 100)
        for i, line in enumerate(lines):
            img = font.render(line, True, WHITE)
            screen.blit(img, img.get_rect(center=(WIDTH // 2, 200 + i * 45)))
        retry.draw(screen, font)
        menu.draw(screen, font)
        pygame.display.flip()
        clock.tick(60)
