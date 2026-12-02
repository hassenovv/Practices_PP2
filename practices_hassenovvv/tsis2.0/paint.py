import pygame
from datetime import datetime

import tools


# --------------------------------------------------
# WINDOW SETTINGS
# --------------------------------------------------

WIDTH = 1000
HEIGHT = 700

TOOLBAR_HEIGHT = 80

FPS = 60


# --------------------------------------------------
# COLORS
# --------------------------------------------------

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

GRAY = (220, 220, 220)


# --------------------------------------------------
# PYGAME SETUP
# --------------------------------------------------

pygame.init()

screen = pygame.display.set_mode(
    (WIDTH, HEIGHT)
)

pygame.display.set_caption("Simple Paint")

clock = pygame.time.Clock()

font = pygame.font.Font(None, 28)

text_font = pygame.font.Font(None, 36)


# --------------------------------------------------
# CANVAS
# --------------------------------------------------

canvas = pygame.Surface(
    (WIDTH, HEIGHT - TOOLBAR_HEIGHT)
)

canvas.fill(WHITE)


# --------------------------------------------------
# CURRENT SETTINGS
# --------------------------------------------------

current_tool = "pencil"

current_color = BLACK

brush_size = 2


# --------------------------------------------------
# MOUSE VARIABLES
# --------------------------------------------------

drawing = False

start_position = None

last_position = None

current_position = None


# --------------------------------------------------
# TEXT VARIABLES
# --------------------------------------------------

typing = False

text_position = None

text = ""


# --------------------------------------------------
# TOOLS
# --------------------------------------------------

tools_list = [
    "pencil",
    "line",
    "rectangle",
    "square",
    "circle",
    "right_triangle",
    "equilateral_triangle",
    "rhombus",
    "eraser",
    "fill",
    "text"
]


# --------------------------------------------------
# TOOL BUTTONS
# --------------------------------------------------

button_width = 85

buttons = []

for i, tool in enumerate(tools_list):

    rect = pygame.Rect(
        5 + i * button_width,
        5,
        80,
        30
    )

    buttons.append((rect, tool))


# --------------------------------------------------
# COLORS
# --------------------------------------------------

colors = [
    BLACK,
    WHITE,
    RED,
    GREEN,
    BLUE,
    YELLOW,
    ORANGE,
    PURPLE,
    BROWN,
    PINK
]


color_buttons = []

for i, color in enumerate(colors):

    rect = pygame.Rect(
        200 + i * 35,
        45,
        30,
        25
    )

    color_buttons.append((rect, color))


# --------------------------------------------------
# SIZE BUTTONS
# --------------------------------------------------

size_buttons = [
    (pygame.Rect(10, 45, 40, 25), 2),
    (pygame.Rect(55, 45, 40, 25), 5),
    (pygame.Rect(100, 45, 40, 25), 10)
]


# --------------------------------------------------
# HELPER FUNCTION
# --------------------------------------------------

def get_canvas_position(mouse_position):

    x = mouse_position[0]

    y = mouse_position[1] - TOOLBAR_HEIGHT

    return (x, y)


# --------------------------------------------------
# DRAW TOOLBAR
# --------------------------------------------------

def draw_toolbar():

    pygame.draw.rect(
        screen,
        GRAY,
        (0, 0, WIDTH, TOOLBAR_HEIGHT)
    )

    # Tool buttons
    for rect, tool in buttons:

        if tool == current_tool:
            color = (160, 195, 255)
        else:
            color = (245, 245, 245)

        pygame.draw.rect(
            screen,
            color,
            rect
        )

        pygame.draw.rect(
            screen,
            BLACK,
            rect,
            1
        )

        image = font.render(
            tool,
            True,
            BLACK
        )

        screen.blit(
            image,
            (
                rect.centerx - image.get_width() // 2,
                rect.centery - image.get_height() // 2
            )
        )

    # Size buttons
    for rect, size in size_buttons:

        if size == brush_size:
            color = (160, 195, 255)
        else:
            color = (245, 245, 245)

        pygame.draw.rect(
            screen,
            color,
            rect
        )

        pygame.draw.rect(
            screen,
            BLACK,
            rect,
            1
        )

        image = font.render(
            str(size),
            True,
            BLACK
        )

        screen.blit(
            image,
            (
                rect.centerx - image.get_width() // 2,
                rect.centery - image.get_height() // 2
            )
        )

    # Color buttons
    for rect, color in color_buttons:

        pygame.draw.rect(
            screen,
            color,
            rect
        )

        pygame.draw.rect(
            screen,
            BLACK,
            rect,
            1
        )


# --------------------------------------------------
# DRAW SHAPE
# --------------------------------------------------

def draw_selected_shape(surface, start, end):

    if current_tool == "line":

        tools.draw_line(
            surface,
            current_color,
            start,
            end,
            brush_size
        )

    elif current_tool == "rectangle":

        tools.draw_rectangle(
            surface,
            current_color,
            start,
            end,
            brush_size
        )

    elif current_tool == "square":

        tools.draw_square(
            surface,
            current_color,
            start,
            end,
            brush_size
        )

    elif current_tool == "circle":

        tools.draw_circle(
            surface,
            current_color,
            start,
            end,
            brush_size
        )

    elif current_tool == "right_triangle":

        tools.draw_right_triangle(
            surface,
            current_color,
            start,
            end,
            brush_size
        )

    elif current_tool == "equilateral_triangle":

        tools.draw_equilateral_triangle(
            surface,
            current_color,
            start,
            end,
            brush_size
        )

    elif current_tool == "rhombus":

        tools.draw_rhombus(
            surface,
            current_color,
            start,
            end,
            brush_size
        )


# --------------------------------------------------
# MAIN LOOP
# --------------------------------------------------

running = True

while running:

    # ------------------------------------------------
    # EVENTS
    # ------------------------------------------------

    for event in pygame.event.get():

        # --------------------------------------------
        # QUIT
        # --------------------------------------------

        if event.type == pygame.QUIT:

            running = False


        # --------------------------------------------
        # KEYBOARD
        # --------------------------------------------

        elif event.type == pygame.KEYDOWN:

            # SAVE
            if (
                event.key == pygame.K_s
                and event.mod & pygame.KMOD_CTRL
            ):

                filename = (
                    "canvas_"
                    + datetime.now().strftime(
                        "%Y-%m-%d_%H-%M-%S"
                    )
                    + ".png"
                )

                pygame.image.save(
                    canvas,
                    filename
                )

                print("Saved:", filename)


            # TEXT
            elif typing:

                if event.key == pygame.K_RETURN:

                    if text != "":

                        image = text_font.render(
                            text,
                            True,
                            current_color
                        )

                        canvas.blit(
                            image,
                            text_position
                        )

                    typing = False
                    text = ""

                elif event.key == pygame.K_ESCAPE:

                    typing = False
                    text = ""

                elif event.key == pygame.K_BACKSPACE:

                    text = text[:-1]

                elif event.unicode.isprintable():

                    text += event.unicode


            # BRUSH SIZE
            elif event.key == pygame.K_1:

                brush_size = 2

            elif event.key == pygame.K_2:

                brush_size = 5

            elif event.key == pygame.K_3:

                brush_size = 10


        # --------------------------------------------
        # MOUSE BUTTON DOWN
        # --------------------------------------------

        elif event.type == pygame.MOUSEBUTTONDOWN:

            # Only left mouse button
            if event.button != 1:
                continue

            # Click on toolbar
            if event.pos[1] < TOOLBAR_HEIGHT:

                # Check tool buttons
                for rect, tool in buttons:

                    if rect.collidepoint(event.pos):

                        current_tool = tool

                # Check size buttons
                for rect, size in size_buttons:

                    if rect.collidepoint(event.pos):

                        brush_size = size

                # Check color buttons
                for rect, color in color_buttons:

                    if rect.collidepoint(event.pos):

                        current_color = color

                continue


            # Mouse position on canvas
            position = get_canvas_position(
                event.pos
            )


            # ----------------------------------------
            # FILL
            # ----------------------------------------

            if current_tool == "fill":

                tools.flood_fill(
                    canvas,
                    position,
                    current_color
                )


            # ----------------------------------------
            # TEXT
            # ----------------------------------------

            elif current_tool == "text":

                typing = True

                text_position = position

                text = ""


            # ----------------------------------------
            # PENCIL
            # ----------------------------------------

            elif current_tool == "pencil":

                drawing = True

                last_position = position

                tools.draw_pencil(
                    canvas,
                    current_color,
                    position,
                    position,
                    brush_size
                )


            # ----------------------------------------
            # ERASER
            # ----------------------------------------

            elif current_tool == "eraser":

                drawing = True

                last_position = position

                tools.draw_pencil(
                    canvas,
                    WHITE,
                    position,
                    position,
                    brush_size * 3
                )


            # ----------------------------------------
            # LINE OR SHAPE
            # ----------------------------------------

            else:

                drawing = True

                start_position = position

                current_position = position


        # --------------------------------------------
        # MOUSE MOVE
        # --------------------------------------------

        elif event.type == pygame.MOUSEMOTION:

            if drawing:

                position = get_canvas_position(
                    event.pos
                )

                # Pencil
                if current_tool == "pencil":

                    tools.draw_pencil(
                        canvas,
                        current_color,
                        last_position,
                        position,
                        brush_size
                    )

                    last_position = position


                # Eraser
                elif current_tool == "eraser":

                    tools.draw_pencil(
                        canvas,
                        WHITE,
                        last_position,
                        position,
                        brush_size * 3
                    )

                    last_position = position


                # Line / shape
                else:

                    current_position = position


        # --------------------------------------------
        # MOUSE BUTTON UP
        # --------------------------------------------

        elif event.type == pygame.MOUSEBUTTONUP:

            if event.button != 1:
                continue

            if not drawing:
                continue

            position = get_canvas_position(
                event.pos
            )

            # Draw line or shape permanently
            if current_tool in [
                "line",
                "rectangle",
                "square",
                "circle",
                "right_triangle",
                "equilateral_triangle",
                "rhombus"
            ]:

                draw_selected_shape(
                    canvas,
                    start_position,
                    position
                )

            drawing = False


    # ==================================================
    # DRAWING THE WINDOW
    # ==================================================

    screen.fill(GRAY)

    # ----------------------------------------------
    # Live preview for line / shapes
    # ----------------------------------------------

    preview = canvas.copy()

    if drawing and current_tool in [
        "line",
        "rectangle",
        "square",
        "circle",
        "right_triangle",
        "equilateral_triangle",
        "rhombus"
    ]:

        draw_selected_shape(
            preview,
            start_position,
            current_position
        )

    # ----------------------------------------------
    # Text preview
    # ----------------------------------------------

    if typing:

        if text != "":

            image = text_font.render(
                text,
                True,
                current_color
            )

            preview.blit(
                image,
                text_position
            )

        # Cursor
        pygame.draw.line(
            preview,
            current_color,
            text_position,
            (
                text_position[0],
                text_position[1] + text_font.get_height()
            ),
            2
        )

    # Put canvas on screen
    screen.blit(
        preview,
        (0, TOOLBAR_HEIGHT)
    )

    # Draw toolbar
    draw_toolbar()

    # Update screen
    pygame.display.flip()

    # Control FPS
    clock.tick(FPS)


pygame.quit()