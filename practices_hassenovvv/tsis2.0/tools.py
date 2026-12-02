import pygame
import math
from collections import deque


# Brush sizes
BRUSH_SIZES = {
    1: 2,
    2: 5,
    3: 10
}


# --------------------------------------------------
# RECTANGLE
# --------------------------------------------------

def make_rect(start, end):
    x = min(start[0], end[0])
    y = min(start[1], end[1])

    width = abs(end[0] - start[0])
    height = abs(end[1] - start[1])

    return pygame.Rect(x, y, width, height)


def draw_rectangle(surface, color, start, end, size):
    rect = make_rect(start, end)

    pygame.draw.rect(
        surface,
        color,
        rect,
        size
    )


# --------------------------------------------------
# LINE
# --------------------------------------------------

def draw_line(surface, color, start, end, size):
    pygame.draw.line(
        surface,
        color,
        start,
        end,
        size
    )


# --------------------------------------------------
# PENCIL
# --------------------------------------------------

def draw_pencil(surface, color, start, end, size):
    pygame.draw.line(
        surface,
        color,
        start,
        end,
        size
    )

    # Make the ends round
    radius = size // 2

    pygame.draw.circle(
        surface,
        color,
        start,
        radius
    )

    pygame.draw.circle(
        surface,
        color,
        end,
        radius
    )


# --------------------------------------------------
# SQUARE
# --------------------------------------------------

def draw_square(surface, color, start, end, size):
    width = abs(end[0] - start[0])
    height = abs(end[1] - start[1])

    side = min(width, height)

    if end[0] >= start[0]:
        x = start[0]
    else:
        x = start[0] - side

    if end[1] >= start[1]:
        y = start[1]
    else:
        y = start[1] - side

    rect = pygame.Rect(x, y, side, side)

    pygame.draw.rect(
        surface,
        color,
        rect,
        size
    )


# --------------------------------------------------
# CIRCLE
# --------------------------------------------------

def draw_circle(surface, color, start, end, size):
    dx = end[0] - start[0]
    dy = end[1] - start[1]

    radius = int(math.sqrt(dx * dx + dy * dy))

    pygame.draw.circle(
        surface,
        color,
        start,
        radius,
        size
    )


# --------------------------------------------------
# RIGHT TRIANGLE
# --------------------------------------------------

def draw_right_triangle(surface, color, start, end, size):

    points = [
        start,
        (start[0], end[1]),
        end
    ]

    pygame.draw.polygon(
        surface,
        color,
        points,
        size
    )


# --------------------------------------------------
# EQUILATERAL TRIANGLE
# --------------------------------------------------

def draw_equilateral_triangle(surface, color, start, end, size):

    base = abs(end[0] - start[0])

    height = base * math.sqrt(3) / 2

    if end[1] >= start[1]:
        top_y = end[1] - height
    else:
        top_y = end[1] + height

    points = [
        (start[0], end[1]),
        (end[0], end[1]),
        ((start[0] + end[0]) / 2, top_y)
    ]

    pygame.draw.polygon(
        surface,
        color,
        points,
        size
    )


# --------------------------------------------------
# RHOMBUS
# --------------------------------------------------

def draw_rhombus(surface, color, start, end, size):

    rect = make_rect(start, end)

    center_x = rect.centerx
    center_y = rect.centery

    points = [
        (center_x, rect.top),
        (rect.right, center_y),
        (center_x, rect.bottom),
        (rect.left, center_y)
    ]

    pygame.draw.polygon(
        surface,
        color,
        points,
        size
    )


# --------------------------------------------------
# FLOOD FILL
# --------------------------------------------------

def flood_fill(surface, position, new_color):

    width, height = surface.get_size()

    x, y = position

    # If the click is outside the canvas
    if x < 0 or x >= width or y < 0 or y >= height:
        return

    old_color = surface.get_at((x, y))[:3]

    # If the old and new colors are the same,
    # there is nothing to do.
    if old_color == new_color:
        return

    queue = deque()

    queue.append((x, y))

    surface.set_at((x, y), new_color)

    while queue:

        current_x, current_y = queue.popleft()

        neighbors = [
            (current_x + 1, current_y),
            (current_x - 1, current_y),
            (current_x, current_y + 1),
            (current_x, current_y - 1)
        ]

        for nx, ny in neighbors:

            if 0 <= nx < width and 0 <= ny < height:

                color = surface.get_at((nx, ny))[:3]

                if color == old_color:

                    surface.set_at(
                        (nx, ny),
                        new_color
                    )

                    queue.append((nx, ny))