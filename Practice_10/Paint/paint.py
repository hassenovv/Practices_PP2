"""Practice 10 - Paint.

Tools (click the buttons or press the key):
  P pencil | R rectangle | C circle | E eraser
Click a color swatch in the toolbar to choose the drawing color.
Hold the left mouse button and drag to draw.
"""
import sys

import pygame

pygame.init()

WIDTH, HEIGHT = 900, 650
TOOLBAR_H = 60
WHITE, BLACK = (255, 255, 255), (0, 0, 0)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paint")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 14)

COLORS = [(0, 0, 0), (255, 0, 0), (0, 160, 0), (0, 0, 255),
          (255, 220, 0), (255, 128, 0), (160, 32, 240), (120, 70, 20)]
TOOLS = [("Pencil", pygame.K_p), ("Rect", pygame.K_r),
         ("Circle", pygame.K_c), ("Eraser", pygame.K_e)]

tool_rects = [pygame.Rect(10 + i * 80, 15, 74, 30) for i in range(len(TOOLS))]
color_rects = [pygame.Rect(350 + i * 36, 15, 30, 30) for i in range(len(COLORS))]


def normalized_rect(p1, p2):
    """Rect between two points (works for any drag direction)."""
    x, y = min(p1[0], p2[0]), min(p1[1], p2[1])
    return pygame.Rect(x, y, abs(p1[0] - p2[0]), abs(p1[1] - p2[1]))


def draw_shape(surface, tool, color, start, end):
    """Draw a rectangle or circle defined by the drag start/end points."""
    if tool == "Rect":
        pygame.draw.rect(surface, color, normalized_rect(start, end), 2)
    elif tool == "Circle":
        # circle fits in the rectangle spanned by the drag
        r = normalized_rect(start, end)
        radius = min(r.width, r.height) // 2
        if radius > 0:
            pygame.draw.circle(surface, color, r.center, radius, 2)


def draw_toolbar(tool, color):
    pygame.draw.rect(screen, (220, 220, 220), (0, 0, WIDTH, TOOLBAR_H))
    for (name, _), r in zip(TOOLS, tool_rects):
        pygame.draw.rect(screen, (150, 200, 255) if name == tool else (245, 245, 245), r)
        pygame.draw.rect(screen, BLACK, r, 1)
        label = font.render(name, True, BLACK)
        screen.blit(label, label.get_rect(center=r.center))
    for c, r in zip(COLORS, color_rects):
        pygame.draw.rect(screen, c, r)
        pygame.draw.rect(screen, BLACK, r, 3 if c == color else 1)


def main():
    canvas = pygame.Surface((WIDTH, HEIGHT))   # the drawing itself
    canvas.fill(WHITE)
    tool, color = "Pencil", BLACK
    drawing = False
    start = last = (0, 0)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            elif event.type == pygame.KEYDOWN:
                for name, key in TOOLS:
                    if event.key == key:
                        tool = name

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if event.pos[1] < TOOLBAR_H:           # click on toolbar
                    for (name, _), r in zip(TOOLS, tool_rects):
                        if r.collidepoint(event.pos):
                            tool = name
                    for c, r in zip(COLORS, color_rects):
                        if r.collidepoint(event.pos):
                            color = c
                else:
                    drawing = True
                    start = last = event.pos

            elif event.type == pygame.MOUSEMOTION and drawing:
                # freehand tools draw immediately on the canvas
                if tool == "Pencil":
                    pygame.draw.line(canvas, color, last, event.pos, 3)
                elif tool == "Eraser":
                    pygame.draw.line(canvas, WHITE, last, event.pos, 24)
                last = event.pos

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and drawing:
                drawing = False
                # shapes are committed to the canvas on release
                draw_shape(canvas, tool, color, start, event.pos)

        screen.blit(canvas, (0, 0))
        # live preview of the shape while dragging
        if drawing and tool in ("Rect", "Circle"):
            draw_shape(screen, tool, color, start, pygame.mouse.get_pos())
        draw_toolbar(tool, color)
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
