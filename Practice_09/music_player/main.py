"""
main.py - Music Player with keyboard controls.

  P = Play     S = Stop     N = Next track     B = Previous (Back)     Q = Quit
Put .wav / .mp3 / .ogg files in the music/ folder (sub-folders are fine).
Run:  python main.py
"""
from pathlib import Path

import pygame

from player import MusicPlayer, format_time

WIDTH, HEIGHT = 700, 460
WHITE = (255, 255, 255)
BLACK = (30, 30, 30)
GREY = (200, 200, 200)
GREEN = (40, 160, 80)
BLUE = (50, 90, 200)
RED = (200, 50, 50)
HERE = Path(__file__).parent


def draw(screen, fonts, player):
    big, normal, small = fonts
    screen.fill(WHITE)
    screen.blit(big.render("Music Player", True, BLACK), (30, 20))

    track = player.current()
    if track is None:
        title = "(no tracks)"
    else:
        title = f"Track {player.index + 1} of {len(player.tracks)}:  {track.stem}"
    screen.blit(normal.render(title, True, BLACK), (30, 85))

    status = "PLAYING" if player.playing else "STOPPED"
    screen.blit(normal.render(status, True, GREEN if player.playing else RED), (30, 120))

    # Progress bar: grey background, blue part = how much has been played
    length = player.length()
    position = min(player.position(), length) if length else 0
    bar = pygame.Rect(30, 165, WIDTH - 60, 22)
    pygame.draw.rect(screen, GREY, bar)
    if length:
        pygame.draw.rect(screen, BLUE, (bar.x, bar.y, int(bar.width * position / length), bar.height))
    pygame.draw.rect(screen, BLACK, bar, 2)
    time_text = f"{format_time(position)} / {format_time(length)}"
    screen.blit(small.render(time_text, True, BLACK), (30, 195))

    # Playlist: the selected track has a ">" in front of it
    for i, item in enumerate(player.tracks[:7]):
        marker = ">" if i == player.index else " "
        screen.blit(small.render(f"{marker} {i + 1}. {item.name}", True, BLACK), (30, 235 + i * 22))

    screen.blit(small.render("P = Play    S = Stop    N = Next    B = Back    Q = Quit",
                             True, BLACK), (30, HEIGHT - 60))
    if player.error:
        screen.blit(small.render(player.error, True, RED), (30, HEIGHT - 30))
    pygame.display.flip()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Music Player")
    clock = pygame.time.Clock()
    fonts = (pygame.font.Font(None, 56), pygame.font.Font(None, 34), pygame.font.Font(None, 26))

    player = MusicPlayer(HERE / "music")

    # key -> what to do
    commands = {
        pygame.K_p: player.play,
        pygame.K_s: player.stop,
        pygame.K_n: player.next,
        pygame.K_b: player.previous,
    }

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    running = False
                elif event.key in commands:
                    commands[event.key]()

        player.update()                  # move on to the next track when one ends
        draw(screen, fonts, player)
        clock.tick(30)

    player.stop()
    pygame.quit()


if __name__ == "__main__":
    main()
