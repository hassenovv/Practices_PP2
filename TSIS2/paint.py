"""
paint.py - Paint app (TSIS 2).  Run:  python paint.py

Tools : pencil, line (live preview), rectangle, square, circle, right triangle,
        equilateral triangle, rhombus, eraser, flood fill, text
Keys  : 1 / 2 / 3 = brush size small / medium / large
        Ctrl+S (or Cmd+S on a Mac) = save the canvas as a time-stamped PNG
Text  : click, type, Enter = put it on the canvas, Escape = cancel
"""
from datetime import datetime
from pathlib import Path

import pygame

import tools

WIDTH, HEIGHT = 1000, 700
TOOLBAR_H = 80
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 40, 40)
GREEN = (40, 170, 70)
BLUE = (40, 80, 220)
YELLOW = (245, 215, 40)
ORANGE = (250, 140, 30)
PURPLE = (150, 60, 190)
BROWN = (130, 80, 40)
PINK = (250, 130, 190)
TOOLBAR_BG = (225, 225, 225)
BUTTON_BG = (245, 245, 245)
BUTTON_ON = (160, 195, 255)
COLORS = [BLACK, WHITE, RED, GREEN, BLUE, YELLOW, ORANGE, PURPLE, BROWN, PINK]

# (text on the button, tool name)
TOOL_BUTTONS = [
    ("Pencil", "pencil"), ("Line", "line"), ("Rect", "rectangle"),
    ("Square", "square"), ("Circle", "circle"), ("R.Tri", "right_triangle"),
    ("E.Tri", "equilateral_triangle"), ("Rhombus", "rhombus"),
    ("Eraser", "eraser"), ("Fill", "fill"), ("Text", "text"),
]
SIZE_BUTTONS = [("S", 1), ("M", 2), ("L", 3)]
SIZE_KEYS = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3}
TEXT_SIZES = {1: 24, 2: 36, 3: 56}     # font height for each brush level
ERASER_SCALE = 3                       # the eraser is 3x thicker than the brush
FREEHAND = ("pencil", "eraser")        # tools that draw while the mouse moves


class PaintApp:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Paint - TSIS 2")
        self.clock = pygame.time.Clock()
        self.ui_font = pygame.font.Font(None, 22)
        self.text_fonts = {level: pygame.font.Font(None, px) for level, px in TEXT_SIZES.items()}

        # The canvas is its own surface: only the drawing lives here, not the toolbar.
        # Saving writes this surface, and flood fill reads its pixels.
        self.canvas = pygame.Surface((WIDTH, HEIGHT - TOOLBAR_H))
        self.canvas.fill(WHITE)

        # Current settings
        self.tool = "pencil"
        self.size_level = 2
        self.color = BLACK

        # Mouse drag state
        self.drawing = False
        self.start = None      # where a shape / line drag began
        self.current = None    # where the mouse is now (for the preview)
        self.last = None       # previous mouse point (pencil / eraser)

        # Text tool state
        self.text_active = False
        self.text_pos = None
        self.text_buffer = ""

        # Short message in the toolbar ("Saved ...")
        self.message = ""
        self.message_until = 0

        # Clickable areas: (rectangle, value, label)
        self.tool_rects = [(pygame.Rect(8 + i * 88, 5, 84, 30), name, label)
                           for i, (label, name) in enumerate(TOOL_BUTTONS)]
        self.size_rects = [(pygame.Rect(8 + i * 44, 42, 40, 30), level, label)
                           for i, (label, level) in enumerate(SIZE_BUTTONS)]
        self.color_rects = [(pygame.Rect(200 + i * 36, 42, 30, 30), color)
                            for i, color in enumerate(COLORS)]

    # ----------------------------------------------------------- settings
    @property
    def brush(self):
        """Thickness in pixels for the chosen size level."""
        return tools.BRUSH_SIZES[self.size_level]

    def stroke_color(self):
        return WHITE if self.tool == "eraser" else self.color     # erasing = painting white

    def stroke_size(self):
        return self.brush * ERASER_SCALE if self.tool == "eraser" else self.brush

    def canvas_pos(self, pos):
        """Window position -> position on the canvas (the toolbar is above it)."""
        return (pos[0], pos[1] - TOOLBAR_H)

    def show_message(self, text):
        self.message = text
        self.message_until = pygame.time.get_ticks() + 3000

    # ---------------------------------------------------------- keyboard
    def handle_key(self, event):
        # Ctrl+S, or Cmd+S on a Mac
        if event.key == pygame.K_s and event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META):
            self.save()
            return

        if self.text_active:                      # while typing, keys are letters
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.commit_text()
            elif event.key == pygame.K_ESCAPE:
                self.cancel_text()
            elif event.key == pygame.K_BACKSPACE:
                self.text_buffer = self.text_buffer[:-1]
            elif event.unicode and event.unicode.isprintable():
                self.text_buffer += event.unicode
            return

        if event.key in SIZE_KEYS:
            self.size_level = SIZE_KEYS[event.key]

    # ------------------------------------------------------------- mouse
    def handle_mouse_down(self, event):
        if event.button != 1:                     # left button only
            return
        if event.pos[1] < TOOLBAR_H:
            self.click_toolbar(event.pos)
            return

        pos = self.canvas_pos(event.pos)
        if self.text_active:                      # clicking elsewhere finishes the old text
            self.commit_text()

        if self.tool == "fill":
            tools.flood_fill(self.canvas, pos, self.color)
        elif self.tool == "text":
            self.text_active = True
            self.text_pos = pos
            self.text_buffer = ""
        elif self.tool in FREEHAND:
            self.drawing = True
            self.last = pos
            tools.draw_stroke(self.canvas, self.stroke_color(), pos, pos, self.stroke_size())
        else:                                     # line or a shape: remember where it began
            self.drawing = True
            self.start = pos
            self.current = pos

    def handle_mouse_move(self, event):
        if not self.drawing:
            return
        pos = self.canvas_pos(event.pos)
        if self.tool in FREEHAND:
            tools.draw_stroke(self.canvas, self.stroke_color(), self.last, pos, self.stroke_size())
            self.last = pos
        else:
            self.current = pos                    # only the preview moves

    def handle_mouse_up(self, event):
        if event.button != 1 or not self.drawing:
            return
        pos = self.canvas_pos(event.pos)
        if self.tool in tools.SHAPES:             # make the shape permanent
            tools.SHAPES[self.tool](self.canvas, self.color, self.start, pos, self.brush)
        self.drawing = False

    def click_toolbar(self, pos):
        for rect, name, _ in self.tool_rects:
            if rect.collidepoint(pos):
                self.commit_text()                # don't lose half-typed text
                self.tool = name
                return
        for rect, level, _ in self.size_rects:
            if rect.collidepoint(pos):
                self.size_level = level
                return
        for rect, color in self.color_rects:
            if rect.collidepoint(pos):
                self.color = color
                return

    # -------------------------------------------------------------- text
    def commit_text(self):
        """Stamp the typed text onto the canvas."""
        if self.text_active and self.text_buffer:
            image = self.text_fonts[self.size_level].render(self.text_buffer, True, self.color)
            self.canvas.blit(image, self.text_pos)
        self.cancel_text()

    def cancel_text(self):
        self.text_active = False
        self.text_buffer = ""
        self.text_pos = None

    def draw_text_preview(self, surface):
        """Typed text + a blinking cursor, drawn on a temporary copy of the canvas."""
        font = self.text_fonts[self.size_level]
        width = 0
        if self.text_buffer:
            image = font.render(self.text_buffer, True, self.color)
            surface.blit(image, self.text_pos)
            width = image.get_width()
        if (pygame.time.get_ticks() // 500) % 2 == 0:        # on for half a second, off for half
            x = self.text_pos[0] + width
            y = self.text_pos[1]
            pygame.draw.line(surface, self.color, (x, y), (x, y + font.get_height()), 2)

    # -------------------------------------------------------------- save
    def save(self):
        """Save the canvas as canvas_YYYY-MM-DD_HH-MM-SS.png next to this file."""
        folder = Path(__file__).parent
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = folder / f"canvas_{stamp}.png"
        number = 1
        while path.exists():                      # two saves in one second must not overwrite
            path = folder / f"canvas_{stamp}_{number}.png"
            number += 1
        pygame.image.save(self.canvas, str(path))
        self.show_message(f"Saved {path.name}")

    # ----------------------------------------------------------- drawing
    def draw_button(self, rect, label, selected):
        pygame.draw.rect(self.screen, BUTTON_ON if selected else BUTTON_BG, rect)
        pygame.draw.rect(self.screen, BLACK, rect, 1)
        image = self.ui_font.render(label, True, BLACK)
        self.screen.blit(image, (rect.centerx - image.get_width() // 2,
                                 rect.centery - image.get_height() // 2))

    def draw_toolbar(self):
        pygame.draw.rect(self.screen, TOOLBAR_BG, (0, 0, WIDTH, TOOLBAR_H))
        for rect, name, label in self.tool_rects:
            self.draw_button(rect, label, name == self.tool)
        for rect, level, label in self.size_rects:
            self.draw_button(rect, label, level == self.size_level)
        for rect, color in self.color_rects:
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, BLACK, rect, 4 if color == self.color else 1)

        if pygame.time.get_ticks() < self.message_until:
            text = self.message
        else:
            text = f"Tool: {self.tool}   Size: {self.brush}px   (keys 1/2/3, Ctrl+S saves)"
        self.screen.blit(self.ui_font.render(text, True, BLACK), (580, 51))

    def draw(self):
        self.screen.fill(TOOLBAR_BG)
        previewing_shape = self.drawing and self.tool in tools.SHAPES
        view = self.canvas
        if previewing_shape or self.text_active:
            view = self.canvas.copy()             # draw the preview on a copy, keep the canvas clean
            if previewing_shape:
                tools.SHAPES[self.tool](view, self.color, self.start, self.current, self.brush)
            if self.text_active:
                self.draw_text_preview(view)
        self.screen.blit(view, (0, TOOLBAR_H))
        self.draw_toolbar()
        pygame.display.flip()

    # --------------------------------------------------------- main loop
    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event)
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_mouse_down(event)
                elif event.type == pygame.MOUSEMOTION:
                    self.handle_mouse_move(event)
                elif event.type == pygame.MOUSEBUTTONUP:
                    self.handle_mouse_up(event)
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()


if __name__ == "__main__":
    PaintApp().run()
