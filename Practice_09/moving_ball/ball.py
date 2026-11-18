"""
ball.py - the Ball class for the Moving Ball game.

The ball only knows its own position and how to move / draw itself.
main.py decides WHEN to call these methods.
"""
import pygame

RED = (255, 0, 0)


class Ball:
    def __init__(self, x, y, radius=25, step=20):
        self.x = x              # x of the CENTRE of the circle
        self.y = y              # y of the CENTRE of the circle
        self.radius = radius    # 25 -> the ball is 50 x 50 pixels
        self.step = step        # pixels moved by one key press

    def move(self, dx, dy, screen_width, screen_height):
        """Try to move by (dx, dy) steps. dx / dy are -1, 0 or 1.

        Returns True if the ball moved and False if the move was ignored
        because the ball would have left the screen.
        """
        new_x = self.x + dx * self.step
        new_y = self.y + dy * self.step

        # The whole circle must stay inside: centre at least 'radius' away from every edge.
        inside_x = self.radius <= new_x <= screen_width - self.radius
        inside_y = self.radius <= new_y <= screen_height - self.radius
        if not (inside_x and inside_y):
            return False        # ignore this key press completely

        self.x, self.y = new_x, new_y
        return True

    def draw(self, surface):
        pygame.draw.circle(surface, RED, (self.x, self.y), self.radius)
