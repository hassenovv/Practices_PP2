"""
main.py - Mickey's Clock.

Shows the current MINUTES and SECONDS of the system clock:
  right hand = minutes, left hand = seconds.
Run:  python main.py        Close the window to quit.
"""
import math
from pathlib import Path

import pygame

from clock import MickeyClock

WIDTH, HEIGHT = 600, 720
CENTER = (WIDTH // 2, 320)
FACE_RADIUS = 280
BACKGROUND = (255, 250, 235)
BLACK = (30, 30, 30)
HERE = Path(__file__).parent                      # the folder this file is in


def draw_face(screen):
    """The round clock face: a circle and 60 tick marks (longer every 5th)."""
    pygame.draw.circle(screen, (255, 255, 255), CENTER, FACE_RADIUS)
    pygame.draw.circle(screen, BLACK, CENTER, FACE_RADIUS, 6)
    for i in range(60):
        angle = math.radians(i * 6)                   # 6 degrees between ticks
        length = 24 if i % 5 == 0 else 10             # long tick every 5 units
        width = 4 if i % 5 == 0 else 2
        # 0 degrees = up: x uses sin, y uses -cos (screen y points down)
        outer = (CENTER[0] + math.sin(angle) * (FACE_RADIUS - 8),
                 CENTER[1] - math.cos(angle) * (FACE_RADIUS - 8))
        inner = (CENTER[0] + math.sin(angle) * (FACE_RADIUS - 8 - length),
                 CENTER[1] - math.cos(angle) * (FACE_RADIUS - 8 - length))
        pygame.draw.line(screen, BLACK, inner, outer, width)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Mickey's Clock")
    clock = pygame.time.Clock()
    digital_font = pygame.font.Font(None, 90)          # built-in font, no file needed

    mickey = MickeyClock(CENTER, HERE / "images" / "mickey_hand.png")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        mickey.update()                                # read the system time

        screen.fill(BACKGROUND)
        draw_face(screen)
        mickey.draw(screen)
        text = digital_font.render(mickey.digital_text(), True, BLACK)
        screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 640))
        pygame.display.flip()

        clock.tick(20)      # 20 redraws per second: the picture changes exactly when the second does

    pygame.quit()


if __name__ == "__main__":
    main()
