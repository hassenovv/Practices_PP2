"""TSIS3 - Racer: program entry point. Run with:  python main.py"""
import pygame

import persistence
import racer
import ui


def main():
    pygame.init()
    screen = pygame.display.set_mode((racer.WIDTH, racer.HEIGHT))
    pygame.display.set_caption("Racer - TSIS3")
    settings = persistence.load_settings()      # saved preferences apply at once

    while True:
        choice = ui.main_menu(screen)
        if choice == "quit":
            break
        if choice == "leaderboard":
            ui.leaderboard_screen(screen)
        elif choice == "settings":
            ui.settings_screen(screen, settings)
        elif choice == "play":
            name = ui.name_entry(screen, settings.get("username", ""))
            if name is None:
                continue
            settings["username"] = name
            persistence.save_settings(settings)
            while True:                          # Retry loop
                result = racer.run_game(screen, settings, name)
                persistence.add_score(name, result["score"], result["distance"], result["coins"])
                if ui.game_over_screen(screen, result) != "retry":
                    break
    pygame.quit()


if __name__ == "__main__":
    main()
