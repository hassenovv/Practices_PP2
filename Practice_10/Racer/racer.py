"""Practice 10 - Racer.

Controls: LEFT / RIGHT arrows (or A / D) move the car.
Dodge the red enemy cars and collect the yellow coins.
The number of collected coins is shown in the top right corner.
"""
import random
import sys

import pygame

pygame.init()

# ---------------------------------------------------------------- settings
WIDTH, HEIGHT = 400, 600
FPS = 60
ROAD_COLOR = (50, 50, 50)
LINE_COLOR = (230, 230, 230)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 20)
big_font = pygame.font.SysFont("Verdana", 48)


class Player(pygame.sprite.Sprite):
    """The car controlled by the user (moves only horizontally)."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (30, 120, 255), (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, (180, 220, 255), (6, 10, 28, 16), border_radius=3)  # windshield
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT - 60))
        self.speed = 6

    def update(self):
        keys = pygame.key.get_pressed()
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and self.rect.left > 0:
            self.rect.x -= self.speed
        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and self.rect.right < WIDTH:
            self.rect.x += self.speed


class Enemy(pygame.sprite.Sprite):
    """An enemy car that drives down the screen and respawns at the top."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (220, 40, 40), (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, (255, 200, 200), (6, 44, 28, 16), border_radius=3)
        self.rect = self.image.get_rect()
        self.speed = 5
        self.respawn()

    def respawn(self):
        """Put the enemy above the screen at a random horizontal position."""
        self.rect.center = (random.randint(30, WIDTH - 30), -random.randint(60, 250))

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.respawn()


class Coin(pygame.sprite.Sprite):
    """A coin at a random place on the road, moving down with the road."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (255, 215, 0), (12, 12), 12)
        pygame.draw.circle(self.image, (200, 150, 0), (12, 12), 12, 2)
        self.rect = self.image.get_rect(center=(random.randint(20, WIDTH - 20), -20))
        self.speed = 4

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:   # missed coin leaves the screen
            self.kill()


def draw_road(offset):
    """Draw the road with a dashed center line scrolling by `offset`."""
    screen.fill(ROAD_COLOR)
    for y in range(-40, HEIGHT, 80):
        pygame.draw.rect(screen, LINE_COLOR, (WIDTH // 2 - 4, y + offset, 8, 40))


def main():
    player = Player()
    enemy = Enemy()
    coins = pygame.sprite.Group()
    all_sprites = pygame.sprite.Group(player, enemy)

    SPAWN_COIN = pygame.USEREVENT + 1
    pygame.time.set_timer(SPAWN_COIN, 1500)   # a new coin every 1.5 s

    collected = 0
    offset = 0
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == SPAWN_COIN:
                coin = Coin()
                coins.add(coin)
                all_sprites.add(coin)

        offset = (offset + 6) % 80
        draw_road(offset)

        all_sprites.update()

        # player picks up coins (the coin is removed from every group)
        for _ in pygame.sprite.spritecollide(player, coins, True):
            collected += 1

        # crash with the enemy ends the game
        if pygame.sprite.collide_rect(player, enemy):
            running = False

        all_sprites.draw(screen)

        # coin counter in the top right corner
        text = font.render(f"Coins: {collected}", True, (255, 255, 0))
        screen.blit(text, (WIDTH - text.get_width() - 10, 10))

        pygame.display.flip()
        clock.tick(FPS)

    # game over screen
    screen.fill((120, 0, 0))
    over = big_font.render("Game Over", True, (255, 255, 255))
    screen.blit(over, over.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
    pygame.display.flip()
    pygame.time.wait(2000)
    pygame.quit()


if __name__ == "__main__":
    main()
