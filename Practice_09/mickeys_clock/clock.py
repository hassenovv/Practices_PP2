"""
clock.py - the clock logic and the hand drawing for Mickey's Clock.

Angle rule used everywhere: 0 degrees = straight up (12 o'clock),
angles grow CLOCKWISE (90 = pointing right, 180 = down, 270 = left).
"""
import math
from datetime import datetime

import pygame


# ---------------------------------------------------------------------
# Pure helper functions (no pygame objects, so they are easy to test)
# ---------------------------------------------------------------------
def time_to_angles(minute, second):
    """Return (minute_hand_angle, second_hand_angle) in degrees.

    60 minutes = 360 degrees -> 6 degrees per minute; same for seconds.
    The minute hand also creeps forward with the seconds (second / 60 of a
    minute), so it moves smoothly instead of jumping once a minute.
    """
    second = min(second, 59)          # a leap second can be reported as 60 or 61: treat it as 59
    second_angle = second * 6
    minute_angle = (minute + second / 60) * 6
    return minute_angle, second_angle


def rotate_vector(x, y, degrees):
    """Turn the point (x, y) clockwise on the screen by 'degrees' around (0, 0).
    (On a screen y points DOWN, so the usual rotation formula looks clockwise.)"""
    rad = math.radians(degrees)
    return (x * math.cos(rad) - y * math.sin(rad),
            x * math.sin(rad) + y * math.cos(rad))


def hand_center(pivot, image_height, angle):
    """Where the CENTRE of the rotated picture must be so that the picture's
    bottom-middle point (the pivot) stays exactly on the clock's centre.

    Before rotating, the pivot is image_height / 2 below the picture's centre.
    After rotating by 'angle' that offset turns too, so we turn it the same way
    and subtract it from the pivot position.
    """
    off_x, off_y = rotate_vector(0, image_height / 2, angle)
    return pivot[0] - off_x, pivot[1] - off_y


# ---------------------------------------------------------------------
# The clock
# ---------------------------------------------------------------------
class MickeyClock:
    def __init__(self, center, image_path, minute_length=210, second_length=150):
        self.center = center
        # Right hand = minutes (as drawn). Left hand = seconds (the same picture mirrored).
        base = self._load_hand(image_path)
        self.minute_image = self._scale_to_length(base, minute_length)
        self.second_image = self._scale_to_length(pygame.transform.flip(base, True, False),
                                                  second_length)
        self.minute = 0
        self.second = 0
        self.update()

    @staticmethod
    def _load_hand(path):
        """Load the hand picture. If the file is missing, draw a plain arrow instead
        so the program still runs."""
        try:
            return pygame.image.load(path).convert_alpha()   # keep the transparent background
        except (pygame.error, FileNotFoundError):
            surface = pygame.Surface((60, 220), pygame.SRCALPHA)
            pygame.draw.rect(surface, (30, 30, 30), (26, 20, 8, 200))
            pygame.draw.polygon(surface, (30, 30, 30), [(30, 0), (50, 40), (10, 40)])
            return surface

    @staticmethod
    def _scale_to_length(image, length):
        """Resize the picture so it is 'length' pixels tall, keeping its proportions."""
        width, height = image.get_size()
        return pygame.transform.smoothscale(image, (max(1, round(width * length / height)), length))

    def update(self):
        """Read the system clock. Called every frame, so we are always in sync with it."""
        now = datetime.now()
        self.minute = now.minute
        self.second = min(now.second, 59)

    def digital_text(self):
        return f"{self.minute:02d}:{self.second:02d}"        # e.g. 07:05

    def _draw_hand(self, screen, image, angle):
        # pygame.transform.rotate turns COUNTER-clockwise, our angle is clockwise -> minus sign
        rotated = pygame.transform.rotate(image, -angle)
        cx, cy = hand_center(self.center, image.get_height(), angle)
        screen.blit(rotated, rotated.get_rect(center=(round(cx), round(cy))))

    def draw(self, screen):
        minute_angle, second_angle = time_to_angles(self.minute, self.second)
        self._draw_hand(screen, self.minute_image, minute_angle)    # right hand
        self._draw_hand(screen, self.second_image, second_angle)    # left hand
        pygame.draw.circle(screen, (30, 30, 30), self.center, 8)    # cap hiding the pivot
