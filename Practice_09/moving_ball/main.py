"""
main.py - Moving Ball game.

Arrow keys move the red ball 20 pixels per key press.
The ball cannot leave the window. Close the window to quit.
Run:  python main.py
"""
import pygame

from ball import Ball

WIDTH, HEIGHT = 810, 610      # 25 + 20*k hits both edges exactly, so the ball can touch every wall
WHITE = (255, 255, 255)
FPS = 60

# Which arrow key means which direction: (dx, dy). y grows DOWNWARDS on a screen.
DIRECTIONS = {
    pygame.K_UP: (0, -1),
    pygame.K_DOWN: (0, 1),
    pygame.K_LEFT: (-1, 0),
    pygame.K_RIGHT: (1, 0),
}


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Moving Ball")
    clock = pygame.time.Clock()

    ball = Ball(WIDTH // 2, HEIGHT // 2)     # start in the middle

    running = True
    while running:
        # 1. Input: handle everything that happened since the last frame
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key in DIRECTIONS:
                # KEYDOWN fires once per press (holding the key does not repeat),
                # so one press = one 20 px step.
                dx, dy = DIRECTIONS[event.key]
                ball.move(dx, dy, WIDTH, HEIGHT)

        # 2. Draw: white background, then the ball on top
        screen.fill(WHITE)
        ball.draw(screen)
        pygame.display.flip()

        # 3. Limit the loop to 60 frames per second
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
