"""Practice 11 - Snake.

Controls: arrow keys.
* Hitting the wall (border) or yourself ends the game.
* Food appears at a random free cell (never on a wall or on the snake).
* Food has a random weight (1-3 points, color shows the weight) and
  disappears after FOOD_LIFETIME ms if it is not eaten (a new one appears).
* Every FOODS_PER_LEVEL foods the level goes up and the snake gets faster.
"""
import random
import sys

import pygame

pygame.init()

# ---------------------------------------------------------------- settings
CELL = 20
COLS, ROWS = 30, 25
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL
FOODS_PER_LEVEL = 3
FOOD_LIFETIME = 5000     # ms before uneaten food disappears
# (weight/points, color, spawn probability)
FOOD_TYPES = [(1, (220, 30, 30), 60), (2, (255, 150, 0), 30), (3, (200, 0, 255), 10)]
START_SPEED = 8          # frames per second = snake speed
SPEED_STEP = 2           # speed added on each new level

BLACK, WALL_COLOR = (0, 0, 0), (90, 90, 90)
GREEN, DARK_GREEN = (0, 200, 0), (0, 140, 0)
RED, WHITE = (220, 30, 30), (255, 255, 255)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 18)
big_font = pygame.font.SysFont("Verdana", 40)


def build_walls():
    """Walls are the outer ring of cells of the grid."""
    walls = set()
    for x in range(COLS):
        walls.add((x, 0))
        walls.add((x, ROWS - 1))
    for y in range(ROWS):
        walls.add((0, y))
        walls.add((COLS - 1, y))
    return walls


def random_food(snake, walls):
    """Return a random cell that is not a wall and not part of the snake."""
    free = [(x, y) for x in range(COLS) for y in range(ROWS)
            if (x, y) not in walls and (x, y) not in snake]
    return random.choice(free)


def new_food(snake, walls):
    """Create food: (position, weight, color, spawn time)."""
    weight, color, _ = random.choices(FOOD_TYPES, weights=[t[2] for t in FOOD_TYPES])[0]
    return random_food(snake, walls), weight, color, pygame.time.get_ticks()


def draw_cell(pos, color):
    pygame.draw.rect(screen, color, (pos[0] * CELL, pos[1] * CELL, CELL - 1, CELL - 1))


def main():
    walls = build_walls()
    snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2), (COLS // 2 - 2, ROWS // 2)]
    direction = (1, 0)
    next_dir = direction
    food, weight, food_color, born = new_food(snake, walls)
    score, level, eaten = 0, 1, 0
    speed = START_SPEED

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                # forbid turning 180 degrees into yourself
                if event.key == pygame.K_UP and direction != (0, 1):
                    next_dir = (0, -1)
                elif event.key == pygame.K_DOWN and direction != (0, -1):
                    next_dir = (0, 1)
                elif event.key == pygame.K_LEFT and direction != (1, 0):
                    next_dir = (-1, 0)
                elif event.key == pygame.K_RIGHT and direction != (-1, 0):
                    next_dir = (1, 0)
        direction = next_dir

        # move: add a new head
        head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

        # collision with a wall (leaving the playing area) or with itself
        if head in walls or head in snake:
            break
        snake.insert(0, head)

        if head == food:
            score += weight                     # points depend on food weight
            eaten += 1
            food, weight, food_color, born = new_food(snake, walls)  # snake grows
            if eaten % FOODS_PER_LEVEL == 0:    # next level -> faster snake
                level += 1
                speed += SPEED_STEP
        else:
            snake.pop()                         # no food: tail follows head

        # food timer: uneaten food disappears and a new one is generated
        if pygame.time.get_ticks() - born > FOOD_LIFETIME:
            food, weight, food_color, born = new_food(snake, walls)

        # ---- drawing
        screen.fill(BLACK)
        for w in walls:
            draw_cell(w, WALL_COLOR)
        draw_cell(food, food_color)
        # shrinking bar under the score shows the remaining food time
        left = max(0, FOOD_LIFETIME - (pygame.time.get_ticks() - born)) / FOOD_LIFETIME
        pygame.draw.rect(screen, food_color, (CELL + 5, CELL + 26, int(120 * left), 6))
        for i, seg in enumerate(snake):
            draw_cell(seg, DARK_GREEN if i == 0 else GREEN)
        info = font.render(f"Score: {score}   Level: {level}", True, WHITE)
        screen.blit(info, (CELL + 5, CELL + 2))

        pygame.display.flip()
        clock.tick(speed)

    # game over
    over = big_font.render("Game Over", True, WHITE)
    stats = font.render(f"Score: {score}   Level: {level}", True, WHITE)
    screen.blit(over, over.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
    screen.blit(stats, stats.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 25)))
    pygame.display.flip()
    pygame.time.wait(2500)
    pygame.quit()


if __name__ == "__main__":
    main()
