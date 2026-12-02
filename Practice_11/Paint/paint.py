"""Practice 11 - Paint.

Tools (click the buttons or press the key):
  P pencil | R rectangle | C circle | E eraser
  S square | T right triangle | Q equilateral triangle | H rhombus
Click a color swatch in the toolbar to choose the drawing color.
Hold the left mouse button and drag to draw.
Mouse wheel: change line thickness of shapes and eraser (1-15 px).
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
TOOLS = [("Pencil", pygame.K_p), ("Rect", pygame.K_r), ("Circle", pygame.K_c),
         ("Eraser", pygame.K_e), ("Square", pygame.K_s), ("R.Tri", pygame.K_t),
         ("Eq.Tri", pygame.K_q), ("Rhombus", pygame.K_h)]

tool_rects = [pygame.Rect(10 + i * 78, 15, 72, 30) for i in range(len(TOOLS))]
color_rects = [pygame.Rect(650 + (i % 4) * 56, 5 + (i // 4) * 28, 50, 24) for i in range(len(COLORS))]


def normalized_rect(p1, p2):
    """Rect between two points (works for any drag direction)."""
    x, y = min(p1[0], p2[0]), min(p1[1], p2[1])
    return pygame.Rect(x, y, abs(p1[0] - p2[0]), abs(p1[1] - p2[1]))


def draw_shape(surface, tool, color, start, end, width):
    """Draw a shape defined by the drag start/end points, outline `width` px."""
    x1, y1 = start
    x2, y2 = end
    if tool == "Square":
      
        side = min(abs(x2 - x1), abs(y2 - y1))
        sx = x1 if x2 >= x1 else x1 - side
        sy = y1 if y2 >= y1 else y1 - side
        pygame.draw.rect(surface, color, (sx, sy, side, side), width)
    elif tool == "R.Tri":
        # right angle in the corner (x1, y2); legs go to start x and end y
        pygame.draw.polygon(surface, color, [(x1, y1), (x1, y2), (x2, y2)], width)
    elif tool == "Eq.Tri":
        # base = horizontal drag width, height = base * sqrt(3) / 2
        base = x2 - x1
        h = abs(base) * 3 ** 0.5 / 2
        apex_y = y1 - h if y2 < y1 else y1 + h  
        pygame.draw.polygon(surface, color,
                            [(x1, y1), (x2, y1), ((x1 + x2) / 2, apex_y)], width)
    elif tool == "Rhombus":
       
        r = normalized_rect(start, end)
        pygame.draw.polygon(surface, color,
                            [(r.centerx, r.top), (r.right, r.centery),
                             (r.centerx, r.bottom), (r.left, r.centery)], width)
    elif tool == "Rect":
        pygame.draw.rect(surface, color, normalized_rect(start, end), width)
    elif tool == "Circle":

        r = normalized_rect(start, end)
        radius = min(r.width, r.height) // 2
        if radius > 0:
            pygame.draw.circle(surface, color, r.center, radius, width)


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


def draw_thickness(color, thickness):
    box = pygame.Rect(10, HEIGHT - 40, 190, 30)
    pygame.draw.rect(screen, (245, 245, 245), box)
    pygame.draw.rect(screen, BLACK, box, 1)
    label = font.render(f"Thickness: {thickness} px", True, BLACK)
    screen.blit(label, (box.x + 8, box.y + 6))
    pygame.draw.line(screen, color, (box.right + 10, box.centery),
                     (box.right + 70, box.centery), thickness)


def main():
    canvas = pygame.Surface((WIDTH, HEIGHT))   
    canvas.fill(WHITE)
    tool, color = "Pencil", BLACK
    thickness = 5                             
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

            elif event.type == pygame.MOUSEWHEEL:
               thickness = max(1, min(15, thickness + event.y))

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if event.pos[1] < TOOLBAR_H:           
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
               
                if tool == "Pencil":
                    pygame.draw.line(canvas, color, last, event.pos, thickness)
                elif tool == "Eraser":
                    pygame.draw.line(canvas, WHITE, last, event.pos, thickness)
                last = event.pos
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and drawing:
                drawing = False
               
                draw_shape(canvas, tool, color, start, event.pos, thickness)

        screen.blit(canvas, (0, 0))

        if drawing and tool not in ("Pencil", "Eraser"):
            draw_shape(screen, tool, color, start, pygame.mouse.get_pos(), thickness)
        draw_toolbar(tool, color)
        draw_thickness(color, thickness)
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()