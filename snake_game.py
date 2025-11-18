import sys
import os
import random
import pygame
from pygame.locals import (
    DOUBLEBUF, OPENGL, QUIT, KEYDOWN, K_ESCAPE, K_r, K_SPACE,
    K_UP, K_DOWN, K_LEFT, K_RIGHT, K_w, K_s, K_a, K_d, USEREVENT,
    MOUSEBUTTONDOWN, MOUSEMOTION
)
from OpenGL.GL import (
    # clears / viewport / matrices
    glClearColor, glClear, GL_COLOR_BUFFER_BIT, glViewport,
    glMatrixMode, GL_PROJECTION, GL_MODELVIEW, glLoadIdentity, glOrtho,
    # states
    glDisable, glEnable, GL_DEPTH_TEST, GL_CULL_FACE, GL_BLEND,
    glBlendFunc, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA,
    # drawing
    glBegin, glEnd, GL_TRIANGLE_FAN, glVertex2f, glColor3f, glTexCoord2f,
    # textures
    glGenTextures, glBindTexture, glTexParameteri, glTexImage2D,
    GL_TEXTURE_2D, GL_RGBA, GL_UNSIGNED_BYTE,
    GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_LINEAR,
    glPixelStorei, GL_UNPACK_ALIGNMENT,
    # transforms (for rotation)
    glPushMatrix, glPopMatrix, glTranslatef, glRotatef
)

# ====================== Image paths (optional) ======================
APPLE_IMG_PATH        = os.path.join(os.path.dirname(__file__), "Images/apple.png")
SNAKE_HEAD_IMG_PATH   = os.path.join(os.path.dirname(__file__), "Images/snake_head.png")
SNAKE_BODY_IMG_PATH   = None
SNAKE_TAIL_IMG_PATH   = os.path.join(os.path.dirname(__file__), "Images/snake_body.png")
CUP_IMG_PATH          = os.path.join(os.path.dirname(__file__), "Images/champion_cup.png")
SCORE_BOARD_IMG_PATH  = os.path.join(os.path.dirname(__file__), "Images/shield-wooden-boards.png")
OBSTACLE_IMG_PATH     = os.path.join(os.path.dirname(__file__), "Images/Brick.png")
# =====================================================================

# ------------------------- Config -------------------------
GRID_W, GRID_H = 30, 20       # board size in cells (playfield ONLY)
UI_H = 3.0                    # extra UI bar height (outside the board)
CELL_PX = 28                  # pixels per grid unit
WIN_W = int(GRID_W * CELL_PX)
WIN_H = int((GRID_H + UI_H) * CELL_PX)  # window includes UI bar

BG_COLOR    = (0.38, 0.72, 0.24)
UI_COLOR    = (0.10, 0.10, 0.14)
SNAKE_HEAD_FALLBACK  = (0.2, 0.9, 0.3)
SNAKE_BODY_FALLBACK  = (0.271, 0.553, 0.992)
APPLE_COLOR = (0.95, 0.2, 0.2)
WALL_COLOR  = (0.25, 0.25, 0.32)
OBSTACLE_COLOR = (0.32, 0.28, 0.22)

# Number of obstacle cells placed in the board interior (0 disables obstacles)
OBSTACLE_COUNT = 20

# Restart button (in grid units, placed in the UI bar)
BTN_W, BTN_H = 6.0, 2.0
BTN_X = GRID_W - BTN_W - 1.0
BTN_Y = GRID_H + (UI_H - BTN_H) / 2.0  # OUTSIDE the board
BTN_COLOR  = (0.98, 0.75, 0.18)
BTN_HOVER  = (1.00, 0.85, 0.28)
BTN_BORDER = (0.18, 0.18, 0.24)
BTN_TEXT   = (0.08, 0.08, 0.10)
RESET_OFFSET_X = 0.0
RESET_OFFSET_Y = 0.1

# Scoreboard (aligned with RESET button)
SCOREBOARD_W = 16.0
SCOREBOARD_H = 3.0
SCOREBOARD_X = 0.4
SCOREBOARD_Y = BTN_Y  # vertical alignment with button
SCOREBOARD_BORDER = (0.18, 0.18, 0.24)
SCORE_TEXT_COLOR  = (0.97, 0.98, 1.00)

ICON_SIZE = 1.4         # apple/cup icon size in grid units
ICON_GAP  = 0.35        # space between icon and number
GROUP_GAP = 1.2         # space between (apple group) and (cup group)
SCORE_PX  = 0.16        # digit pixel width
SCORE_PY  = 0.16        # digit pixel height

MOVE_EVENT = USEREVENT + 1
BASE_MS = 140
MIN_MS  = 65

BEST_FILE = os.path.join(os.path.dirname(__file__), "snake_best.txt")

# Minimal 5x7 pixel font for letters + digits
FONT_5x7 = {
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "E": ["11111","10000","11110","10000","10000","10000","11111"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "0": ["11111","10001","10001","10001","10001","10001","11111"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["11110","00001","00001","01110","10000","10000","11111"],
    "3": ["11110","00001","00001","01110","00001","00001","11110"],
    "4": ["10010","10010","10010","11111","00010","00010","00010"],
    "5": ["11111","10000","10000","11110","00001","00001","11110"],
    "6": ["11111","10000","10000","11110","10001","10001","11110"],
    "7": ["11111","00001","00010","00100","01000","10000","10000"],
    "8": ["11110","10001","10001","11110","10001","10001","11110"],
    "9": ["11110","10001","10001","11111","00001","00001","11111"],
}
# ----------------------------------------------------------

def set_title(score, best, paused=False, game_over=False):
    status = "PAUSED" if paused else ("GAME OVER" if game_over else "SNAKE")
    pygame.display.set_caption(f"{status}  |  Score: {score}  Best: {best}  |  Click 'Restart' above")

def ortho_to_grid(width, height):
    """Orthographic projection in GRID units: width=GRID_W, height=GRID_H+UI_H."""
    glViewport(0, 0, width, height)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, GRID_W, 0, GRID_H + UI_H, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

def draw_rect(x, y, w, h, color):
    glColor3f(*color)
    glBegin(GL_TRIANGLE_FAN)
    glVertex2f(x,     y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x,     y + h)
    glEnd()

def draw_cell(x, y, color):
    draw_rect(x, y, 1.0, 1.0, color)

def draw_border():
    # Border ONLY around the board (0..GRID_W-1, 0..GRID_H-1)
    for x in range(GRID_W):
        draw_cell(x, GRID_H - 1, WALL_COLOR)
        draw_cell(x, 0,           WALL_COLOR)
    for y in range(GRID_H):
        draw_cell(0,          y, WALL_COLOR)
        draw_cell(GRID_W - 1, y, WALL_COLOR)

def place_apple(snake, obstacles=None):
    snake_set = set(snake)
    obs_set = set(obstacles) if obstacles else set()
    free = [(x, y) for x in range(1, GRID_W - 1)
                  for y in range(1, GRID_H - 1)  # stays inside board, not UI
                  if (x, y) not in snake_set and (x, y) not in obs_set]
    return random.choice(free) if free else None

def generate_obstacles(snake, count):
    """Return a set of 'count' obstacle cells not overlapping snake or borders."""
    if count <= 0:
        return set()
    snake_set = set(snake)
    candidates = [(x, y) for x in range(1, GRID_W - 1)
                          for y in range(1, GRID_H - 1)
                          if (x, y) not in snake_set]
    random.shuffle(candidates)
    return set(candidates[:min(count, len(candidates))])

def next_interval_ms(length):
    return max(MIN_MS, BASE_MS - (length - 1) * 2)

def screen_to_grid(mx, my):
    """Convert mouse pixel coords to grid coords (float) over full (board+UI) space."""
    surf = pygame.display.get_surface()
    w, h = surf.get_size()
    gx = (mx / float(w)) * GRID_W
    gy = ((h - my) / float(h)) * (GRID_H + UI_H)
    return gx, gy

def point_in_rect(px, py, x, y, w, h):
    return (x <= px <= x + w) and (y <= py <= y + h)

def draw_ui_bar():
    # Full-width UI bar background outside board
    draw_rect(0.0, GRID_H, float(GRID_W), UI_H, UI_COLOR)

def draw_restart_button(hover=False):
    # Button body + border
    draw_rect(BTN_X, BTN_Y, BTN_W, BTN_H, BTN_HOVER if hover else BTN_COLOR)
    draw_rect(BTN_X, BTN_Y, BTN_W, 0.08, BTN_BORDER)  # bottom
    draw_rect(BTN_X, BTN_Y + BTN_H - 0.08, BTN_W, 0.08, BTN_BORDER)  # top
    draw_rect(BTN_X, BTN_Y, 0.08, BTN_H, BTN_BORDER)  # left
    draw_rect(BTN_X + BTN_W - 0.08, BTN_Y, 0.08, BTN_H, BTN_BORDER)  # right

    # "RESET" using 5x7 font (centered) with adjustable offsets
    label = "RESET"
    px = 0.12
    py = 0.12
    char_w = 5 * px
    char_h = 7 * py
    gap   = 1 * px
    text_w = len(label) * char_w + (len(label) - 1) * gap
    text_h = char_h
    tx = BTN_X + (BTN_W - text_w) / 2.0 + RESET_OFFSET_X
    ty = BTN_Y + (BTN_H - text_h) / 2.0 + RESET_OFFSET_Y
    draw_text_5x7(tx, ty, px, py, label, BTN_TEXT)

def draw_text_5x7(x, y, pxw, pxh, text, color):
    glColor3f(*color)
    cursor_x = x
    for ch in text:
        pattern = FONT_5x7.get(ch.upper())
        if pattern is None:
            cursor_x += (5 * pxw) + (1 * pxw)
            continue
        for row_idx, row in enumerate(pattern):
            for col_idx, c in enumerate(row):
                if c == "1":
                    rx = cursor_x + col_idx * pxw
                    ry = y + (6 - row_idx) * pxh  # invert so first row is top
                    draw_rect(rx, ry, pxw, pxh, color)
        cursor_x += (5 * pxw) + (1 * pxw)  # char width + 1px gap

# --------- Textures ----------
APPLE_TEX = None
SNAKE_HEAD_TEX = None
SNAKE_BODY_TEX = None
SNAKE_TAIL_TEX = None
CUP_TEX = None
SCORE_BOARD_TEX = None
OBSTACLE_TEX = None

def load_texture(path, smooth=False):
    """Load a PNG with alpha as an OpenGL texture. Returns texture id or None."""
    if not path:
        return None
    try:
        surf = pygame.image.load(path).convert_alpha()
    except Exception:
        return None
    # Flip vertically so texcoords (0,0)=bottom-left
    surf = pygame.transform.flip(surf, False, True)
    tex_data = pygame.image.tostring(surf, "RGBA", False)
    w, h = surf.get_size()

    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)

    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    filt = GL_LINEAR if smooth else GL_NEAREST
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, filt)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, filt)

    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, tex_data)

    glBindTexture(GL_TEXTURE_2D, 0)
    return tex_id

def draw_textured_rect(x, y, w, h, tex_id):
    """Draw a textured quad at (x,y) of size (w,h) in grid units."""
    if not tex_id:
        return
    glColor3f(1.0, 1.0, 1.0)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, tex_id)

    glBegin(GL_TRIANGLE_FAN)
    glTexCoord2f(0.0, 0.0); glVertex2f(x,     y)
    glTexCoord2f(1.0, 0.0); glVertex2f(x + w, y)
    glTexCoord2f(1.0, 1.0); glVertex2f(x + w, y + h)
    glTexCoord2f(0.0, 1.0); glVertex2f(x,     y + h)
    glEnd()

    glBindTexture(GL_TEXTURE_2D, 0)
    glDisable(GL_TEXTURE_2D)

def draw_textured_rect_rot(x, y, w, h, tex_id, angle_deg=0.0):
    """Draw a textured quad rotated around its center by angle_deg."""
    if not tex_id:
        return
    cx, cy = x + w * 0.5, y + h * 0.5
    glColor3f(1.0, 1.0, 1.0)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, tex_id)

    glPushMatrix()
    glTranslatef(cx, cy, 0.0)
    glRotatef(angle_deg, 0.0, 0.0, 1.0)
    hw, hh = w * 0.5, h * 0.5
    glBegin(GL_TRIANGLE_FAN)
    glTexCoord2f(0.0, 0.0); glVertex2f(-hw, -hh)
    glTexCoord2f(1.0, 0.0); glVertex2f( hw, -hh)
    glTexCoord2f(1.0, 1.0); glVertex2f( hw,  hh)
    glTexCoord2f(0.0, 1.0); glVertex2f(-hw,  hh)
    glEnd()
    glPopMatrix()

    glBindTexture(GL_TEXTURE_2D, 0)
    glDisable(GL_TEXTURE_2D)

# ---------------------- Scoreboard -----------------------
def draw_scoreboard(score, best):
    # Background board (image or styled rect)
    if SCORE_BOARD_TEX:
        draw_textured_rect(SCOREBOARD_X, SCOREBOARD_Y, SCOREBOARD_W, SCOREBOARD_H, SCORE_BOARD_TEX)
    else:
        # panel + border
        draw_rect(SCOREBOARD_X, SCOREBOARD_Y, SCOREBOARD_W, SCOREBOARD_H, (0.12, 0.12, 0.17))
        # border
        draw_rect(SCOREBOARD_X, SCOREBOARD_Y, SCOREBOARD_W, 0.06, SCOREBOARD_BORDER)  # bottom
        draw_rect(SCOREBOARD_X, SCOREBOARD_Y + SCOREBOARD_H - 0.06, SCOREBOARD_W, 0.06, SCOREBOARD_BORDER)  # top
        draw_rect(SCOREBOARD_X, SCOREBOARD_Y, 0.06, SCOREBOARD_H, SCOREBOARD_BORDER)  # left
        draw_rect(SCOREBOARD_X + SCOREBOARD_W - 0.06, SCOREBOARD_Y, 0.06, SCOREBOARD_H, SCOREBOARD_BORDER)  # right

    # Layout within the scoreboard
    center_y = (SCOREBOARD_Y + (SCOREBOARD_H - ICON_SIZE) / 2.0) - 0.2
    x_cursor = SCOREBOARD_X + 3.4  # left padding

    # Apple group (current score)
    if APPLE_TEX:
        draw_textured_rect(x_cursor, center_y, ICON_SIZE, ICON_SIZE, APPLE_TEX)
    else:
        draw_rect(x_cursor, center_y, ICON_SIZE, ICON_SIZE, APPLE_COLOR)
    x_cursor += ICON_SIZE + ICON_GAP
    draw_int_number(x_cursor, center_y + (ICON_SIZE - 7 * SCORE_PY) / 2.0, score, SCORE_PX, SCORE_PY, SCORE_TEXT_COLOR)

    # Cup group (best score)
    # start from halfway + some gap
    x_cursor = SCOREBOARD_X + SCOREBOARD_W * 0.5 + GROUP_GAP * 0.5
    if CUP_TEX:
        draw_textured_rect(x_cursor, center_y, ICON_SIZE, ICON_SIZE, CUP_TEX)
    else:
        draw_rect(x_cursor, center_y, ICON_SIZE, ICON_SIZE, (0.95, 0.85, 0.2))
    x_cursor += ICON_SIZE + ICON_GAP
    draw_int_number(x_cursor, center_y + (ICON_SIZE - 7 * SCORE_PY) / 2.0, best, SCORE_PX, SCORE_PY, SCORE_TEXT_COLOR)

def draw_int_number(x, y, value, px, py, color):
    s = str(int(value))
    glColor3f(*color)
    cursor_x = x
    for ch in s:
        pattern = FONT_5x7.get(ch)
        if pattern is None:
            cursor_x += (5 * px) + (1 * px)
            continue
        for row_idx, row in enumerate(pattern):
            for col_idx, c in enumerate(row):
                if c == "1":
                    rx = cursor_x + col_idx * px
                    ry = y + (6 - row_idx) * py
                    draw_rect(rx, ry, px, py, color)
        cursor_x += (5 * px) + (1 * px)

# ----------------------------------------------------------

def load_best_from_file():
    try:
        with open(BEST_FILE, "r", encoding="utf-8") as f:
            val = int(f.read().strip())
            return max(0, val)
    except Exception:
        return 0

def save_best_to_file(best):
    try:
        with open(BEST_FILE, "w", encoding="utf-8") as f:
            f.write(str(int(best)))
    except Exception:
        pass

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H), DOUBLEBUF | OPENGL)
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_CULL_FACE)
    glEnable(GL_BLEND)  # enable alpha blending for PNG transparency
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glClearColor(*BG_COLOR, 1.0)
    ortho_to_grid(WIN_W, WIN_H)
    clock = pygame.time.Clock()

    # Load textures
    global APPLE_TEX, SNAKE_HEAD_TEX, SNAKE_BODY_TEX, SNAKE_TAIL_TEX, CUP_TEX, SCORE_BOARD_TEX, OBSTACLE_TEX
    APPLE_TEX       = load_texture(APPLE_IMG_PATH, smooth=False)
    SNAKE_HEAD_TEX  = load_texture(SNAKE_HEAD_IMG_PATH, smooth=False)
    SNAKE_BODY_TEX  = load_texture(SNAKE_BODY_IMG_PATH, smooth=False)
    SNAKE_TAIL_TEX  = load_texture(SNAKE_TAIL_IMG_PATH, smooth=False)
    CUP_TEX         = load_texture(CUP_IMG_PATH, smooth=False)
    SCORE_BOARD_TEX = load_texture(SCORE_BOARD_IMG_PATH, smooth=False)
    OBSTACLE_TEX    = load_texture(OBSTACLE_IMG_PATH, smooth=False)

    # Game state
    snake = [(GRID_W // 2, GRID_H // 2)]
    direction = (1, 0)  # dx, dy
    pending_dir = direction
    obstacles = generate_obstacles(snake, OBSTACLE_COUNT)
    apple = place_apple(snake, obstacles)
    score = 0
    best = load_best_from_file()
    paused = False
    game_over = False
    hover_restart = False
    game_started = False

    pygame.time.set_timer(MOVE_EVENT, 0)  # Don't start moving until first key press
    set_title(score, best)

    def dir_to_angle(d):
        dx, dy = d
        if   dx == 1 and dy == 0:  return 0.0    # right
        elif dx == -1 and dy == 0: return 180.0  # left
        elif dx == 0 and dy == 1:  return 90.0   # up
        elif dx == 0 and dy == -1: return -90.0  # down
        return 0.0

    def commit_best():
        nonlocal best, score
        if score > best:
            best = score
            save_best_to_file(best)

    def reset():
        nonlocal snake, direction, pending_dir, apple, obstacles, score, paused, game_over, hover_restart, game_started
        commit_best()
        snake = [(GRID_W // 2, GRID_H // 2)]
        direction = (1, 0)
        pending_dir = direction
        obstacles = generate_obstacles(snake, OBSTACLE_COUNT)
        apple = place_apple(snake, obstacles)
        score = 0
        paused = False
        game_over = False
        hover_restart = False
        game_started = False
        pygame.time.set_timer(MOVE_EVENT, 0)  # Stop the timer until first key press
        set_title(score, best)

    while True:
        # ------------ Events ------------
        for event in pygame.event.get():
            if event.type == QUIT:
                commit_best()
                pygame.quit()
                sys.exit()

            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    commit_best()
                    pygame.quit()
                    sys.exit()
                elif event.key == K_r:
                    reset()
                elif event.key == K_SPACE and not game_over:
                    paused = not paused
                    set_title(score, best, paused=paused)
                else:
                    if event.key in (K_UP, K_w):      new_dir = (0, 1)
                    elif event.key in (K_DOWN, K_s):  new_dir = (0, -1)
                    elif event.key in (K_LEFT, K_a):  new_dir = (-1, 0)
                    elif event.key in (K_RIGHT, K_d): new_dir = (1, 0)
                    else:
                        new_dir = None
                    if new_dir is not None and not paused and not game_over:
                        if len(snake) == 1 or (new_dir[0] != -direction[0] or new_dir[1] != -direction[1]):
                            pending_dir = new_dir
                            # Start the game on first valid key press
                            if not game_started:
                                game_started = True
                                direction = new_dir
                                pygame.time.set_timer(MOVE_EVENT, BASE_MS)

            if event.type == MOUSEMOTION:
                mx, my = event.pos
                gx, gy = screen_to_grid(mx, my)
                hover_restart = point_in_rect(gx, gy, BTN_X, BTN_Y, BTN_W, BTN_H)

            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                gx, gy = screen_to_grid(mx, my)
                if point_in_rect(gx, gy, BTN_X, BTN_Y, BTN_W, BTN_H):
                    reset()

            if event.type == MOVE_EVENT and not paused and not game_over:
                direction = pending_dir
                head_x, head_y = snake[0]
                dx, dy = direction
                nx, ny = head_x + dx, head_y + dy

                # Collide with the board walls (not the UI bar)
                if nx <= 0 or nx >= GRID_W - 1 or ny <= 0 or ny >= GRID_H - 1:
                    game_over = True

                # Collide with obstacles
                if not game_over and (nx, ny) in obstacles:
                    game_over = True

                # Collide with self
                if not game_over and (nx, ny) in snake:
                    game_over = True

                if game_over:
                    commit_best()
                    set_title(score, best, game_over=True)
                else:
                    ate = (apple is not None and (nx, ny) == apple)
                    snake.insert(0, (nx, ny))
                    if ate:
                        score += 1
                        apple = place_apple(snake, obstacles)
                        pygame.time.set_timer(MOVE_EVENT, next_interval_ms(len(snake)))
                        set_title(score, best)
                    else:
                        snake.pop()

        # ------------ Render ------------
        glClear(GL_COLOR_BUFFER_BIT)

        # Board
        draw_border()

        # Obstacles
        if 'obstacles' in locals() and OBSTACLE_COUNT > 0:
            for (ox, oy) in obstacles:
                if OBSTACLE_TEX:
                    draw_textured_rect(ox, oy, 1.0, 1.0, OBSTACLE_TEX)
                else:
                    draw_cell(ox, oy, OBSTACLE_COLOR)

        # Apple
        if apple:
            if APPLE_TEX:
                draw_textured_rect(apple[0], apple[1], 1.0, 1.0, APPLE_TEX)
            else:
                draw_cell(apple[0], apple[1], APPLE_COLOR)

        # Snake (head, body, tail)
        if snake:
            # head
            hx, hy = snake[0]
            if SNAKE_HEAD_TEX:
                angle = dir_to_angle(direction)
                draw_textured_rect_rot(hx, hy, 1.0, 1.0, SNAKE_HEAD_TEX, angle)
            else:
                draw_cell(hx, hy, SNAKE_HEAD_FALLBACK)

            # body segments (excluding head & tail)
            body_segments = snake[1:-1] if len(snake) > 2 else []
            for (x, y) in body_segments:
                if SNAKE_BODY_TEX:
                    draw_textured_rect(x, y, 1.0, 1.0, SNAKE_BODY_TEX)
                else:
                    draw_cell(x, y, SNAKE_BODY_FALLBACK)

            # tail (last segment), rotated to face towards previous segment
            if len(snake) >= 2:
                tx, ty = snake[-1]
                if len(snake) >= 2:
                    # direction from tail -> previous segment
                    pvx = snake[-2][0] - tx
                    pvy = snake[-2][1] - ty
                else:
                    pvx, pvy = (1, 0)
                tail_angle = dir_to_angle((pvx, pvy))
                if SNAKE_TAIL_TEX:
                    draw_textured_rect_rot(tx, ty, 1.0, 1.0, SNAKE_TAIL_TEX, tail_angle)
                else:
                    draw_cell(tx, ty, SNAKE_BODY_FALLBACK)

        # UI (outside board)
        draw_ui_bar()
        draw_scoreboard(score, best)
        draw_restart_button(hover=hover_restart)

        pygame.display.flip()
        clock.tick(120)

if __name__ == "__main__":
    main()
