"""
tools.py - drawing helpers for the paint app (TSIS 2).

Everything here draws on a pygame Surface and knows nothing about the
window, the mouse or the keyboard. paint.py decides WHEN to call these.

Every shape function has the same signature:
    draw_xxx(surface, color, start, end, size)
        start = where the mouse button went down  (x, y)
        end   = where the mouse is now / was released (x, y)
        size  = line thickness in pixels
so paint.py can call any of them the same way.
"""
import math
from collections import deque

import pygame

# Brush size levels -> thickness in pixels (keys 1 / 2 / 3, buttons S / M / L)
BRUSH_SIZES = {1: 2, 2: 5, 3: 10}


def _sign(value):
    """+1 for 0 or positive numbers, -1 for negative ones."""
    return 1 if value >= 0 else -1


def make_rect(start, end):
    """Rect from two opposite corners. Works for any drag direction."""
    x = min(start[0], end[0])
    y = min(start[1], end[1])
    return pygame.Rect(x, y, abs(end[0] - start[0]), abs(end[1] - start[1]))


# ---------------------------------------------------------------------
# Freehand and straight line (task 1)
# ---------------------------------------------------------------------
def draw_stroke(surface, color, start, end, size):
    """A thick line with round ends.

    pygame.draw.line with a big width has flat ends, so a curve made of many
    short lines would look broken. A circle at each end fills those gaps.
    With start == end it draws a single dot (used for the first click).
    """
    pygame.draw.line(surface, color, start, end, size)
    radius = size // 2
    if radius >= 1:
        pygame.draw.circle(surface, color, start, radius)
        pygame.draw.circle(surface, color, end, radius)


# ---------------------------------------------------------------------
# Shapes (Practice 10-11, now with a brush size)
# ---------------------------------------------------------------------
def draw_rectangle(surface, color, start, end, size):
    pygame.draw.rect(surface, color, make_rect(start, end), size)


def draw_square(surface, color, start, end, size):
    side = min(abs(end[0] - start[0]), abs(end[1] - start[1]))   # shorter side wins
    corner = (start[0] + _sign(end[0] - start[0]) * side,
              start[1] + _sign(end[1] - start[1]) * side)
    pygame.draw.rect(surface, color, make_rect(start, corner), size)


def draw_circle(surface, color, start, end, size):
    """Centre = where you clicked, radius = distance to the mouse."""
    radius = int(math.hypot(end[0] - start[0], end[1] - start[1]))
    if radius >= 1:
        pygame.draw.circle(surface, color, start, radius, size)


def right_triangle_points(start, end):
    """Right angle at the bottom-left corner of the drag area."""
    return [(start[0], start[1]), (start[0], end[1]), (end[0], end[1])]


def draw_right_triangle(surface, color, start, end, size):
    pygame.draw.polygon(surface, color, right_triangle_points(start, end), size)


def equilateral_triangle_points(start, end):
    """Base runs from start.x to end.x at the height of end.y.
    The third point is placed so all three sides are equal:
    height = base * sqrt(3) / 2. Dragging upwards flips the triangle."""
    base = abs(end[0] - start[0])
    height = base * math.sqrt(3) / 2
    apex_y = end[1] - height if end[1] >= start[1] else end[1] + height
    return [(start[0], end[1]), (end[0], end[1]), ((start[0] + end[0]) / 2, apex_y)]


def draw_equilateral_triangle(surface, color, start, end, size):
    pygame.draw.polygon(surface, color, equilateral_triangle_points(start, end), size)


def rhombus_points(start, end):
    """A diamond whose four corners touch the middle of each side of the drag area."""
    rect = make_rect(start, end)
    cx, cy = rect.center
    return [(cx, rect.top), (rect.right, cy), (cx, rect.bottom), (rect.left, cy)]


def draw_rhombus(surface, color, start, end, size):
    pygame.draw.polygon(surface, color, rhombus_points(start, end), size)


# name used by paint.py -> function. "line" is the straight-line tool.
SHAPES = {
    "line": draw_stroke,
    "rectangle": draw_rectangle,
    "square": draw_square,
    "circle": draw_circle,
    "right_triangle": draw_right_triangle,
    "equilateral_triangle": draw_equilateral_triangle,
    "rhombus": draw_rhombus,
}


# ---------------------------------------------------------------------
# Flood fill (task 3)
# ---------------------------------------------------------------------
def flood_fill(surface, pos, new_color):
    """Paint the clicked area with new_color. The area is every pixel that
    touches the clicked one (up / down / left / right) and has the SAME colour
    as it. Other colours are the "walls", so the fill stops there.

    Breadth-first search with a queue: take a pixel, look at its 4 neighbours,
    paint and queue every neighbour that still has the old colour.
    """
    width, height = surface.get_size()
    x, y = pos
    if not (0 <= x < width and 0 <= y < height):
        return

    target = tuple(surface.get_at((x, y)))[:3]      # colour we are replacing (R, G, B)
    fill = tuple(new_color)[:3]
    if target == fill:                               # nothing to do (and would never end)
        return

    surface.lock()                                   # faster get_at / set_at
    try:
        surface.set_at((x, y), fill)
        queue = deque([(x, y)])
        while queue:
            cx, cy = queue.popleft()
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    if tuple(surface.get_at((nx, ny)))[:3] == target:
                        surface.set_at((nx, ny), fill)   # painting it also marks it "visited"
                        queue.append((nx, ny))
    finally:
        surface.unlock()
