import math
import pygame
from game.rules import LADDERS, SLIDES


def get_square_pos(square_number, board_x, board_y, cell_size):
    zero_based = square_number - 1
    row_from_bottom = zero_based // 10
    col_in_row = zero_based % 10

    if row_from_bottom % 2 == 0:
        col = col_in_row
    else:
        col = 9 - col_in_row

    row_from_top = 9 - row_from_bottom
    x = board_x + col * cell_size
    y = board_y + row_from_top * cell_size
    return x, y


def get_square_center(square_number, board_x, board_y, cell_size):
    x, y = get_square_pos(square_number, board_x, board_y, cell_size)
    return x + cell_size // 2, y + cell_size // 2


def _draw_golden_ladder(screen, start_pos, end_pos):
    x1, y1 = start_pos
    x2, y2 = end_pos
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 20:
        return

    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux

    # Acorta 8 px en cada punta para no tapar el número de la casilla
    trim = 8.0
    sx1, sy1 = x1 + ux * trim, y1 + uy * trim
    sx2, sy2 = x2 - ux * trim, y2 - uy * trim
    sdx, sdy = sx2 - sx1, sy2 - sy1
    s_len = math.hypot(sdx, sdy)

    rail_offset = 6.5
    l1_start = (sx1 + nx * rail_offset, sy1 + ny * rail_offset)
    l1_end = (sx2 + nx * rail_offset, sy2 + ny * rail_offset)
    l2_start = (sx1 - nx * rail_offset, sy1 - ny * rail_offset)
    l2_end = (sx2 - nx * rail_offset, sy2 - ny * rail_offset)

    # Sombra suave justo debajo de cada riel
    sh = 3
    pygame.draw.line(screen, (10, 12, 20), (l1_start[0] + sh, l1_start[1] + sh), (l1_end[0] + sh, l1_end[1] + sh), 4)
    pygame.draw.line(screen, (10, 12, 20), (l2_start[0] + sh, l2_start[1] + sh), (l2_end[0] + sh, l2_end[1] + sh), 4)

    # Peldaños transversales entre ambos rieles
    steps = max(4, int(s_len // 16))
    for i in range(1, steps):
        t = i / steps
        px = sx1 + sdx * t
        py = sy1 + sdy * t
        r_a = (px + nx * rail_offset, py + ny * rail_offset)
        r_b = (px - nx * rail_offset, py - ny * rail_offset)
        pygame.draw.line(screen, (120, 80, 22), (r_a[0] + 1, r_a[1] + 2), (r_b[0] + 1, r_b[1] + 2), 3)
        pygame.draw.line(screen, (242, 198, 94), r_a, r_b, 2)

    # Rieles laterales dorados con brillo superior
    pygame.draw.line(screen, (182, 130, 40), l1_start, l1_end, 4)
    pygame.draw.line(screen, (182, 130, 40), l2_start, l2_end, 4)
    pygame.draw.line(screen, (252, 226, 140), l1_start, l1_end, 2)
    pygame.draw.line(screen, (252, 226, 140), l2_start, l2_end, 2)


def _draw_arcane_serpent(screen, head_pos, tail_pos):
    x1, y1 = head_pos
    x2, y2 = tail_pos
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 15:
        return

    nx, ny = -dy / length, dx / length
    segments = 28
    wave_amp = min(11.0, length * 0.10)
    waves = 2.0

    spine_pts = []
    for i in range(segments + 1):
        t = i / segments
        envelope = math.sin(t * math.pi)
        offset = math.sin(t * math.pi * 2 * waves) * wave_amp * envelope
        px = x1 + dx * t + nx * offset
        py = y1 + dy * t + ny * offset
        spine_pts.append((int(px), int(py)))

    shadow_pts = [(p[0] + 2, p[1] + 3) for p in spine_pts]
    pygame.draw.lines(screen, (10, 8, 20), False, shadow_pts, 8)

    for i in range(len(spine_pts) - 1):
        t = i / len(spine_pts)
        thickness = max(2, int(7 * (1 - t * 0.65)))
        pygame.draw.line(screen, (108, 42, 160), spine_pts[i], spine_pts[i + 1], thickness + 2)
        pygame.draw.line(screen, (170, 92, 232), spine_pts[i], spine_pts[i + 1], max(2, thickness - 1))
        if i % 4 == 0:
            pygame.draw.circle(screen, (224, 175, 255), spine_pts[i], max(1, thickness // 3))

    hx, hy = spine_pts[0]
    pygame.draw.circle(screen, (92, 30, 142), (hx, hy), 7)
    pygame.draw.circle(screen, (166, 86, 228), (hx, hy), 5)
    pygame.draw.circle(screen, (255, 222, 95), (hx - 2, hy - 2), 2)
    pygame.draw.circle(screen, (255, 222, 95), (hx + 2, hy - 2), 2)


def _draw_crown(screen, cx, cy):
    pts = [
        (cx - 10, cy + 5),
        (cx - 12, cy - 4),
        (cx - 5, cy),
        (cx, cy - 7),
        (cx + 5, cy),
        (cx + 12, cy - 4),
        (cx + 10, cy + 5),
    ]
    pygame.draw.polygon(screen, (255, 225, 120), pts)
    pygame.draw.polygon(screen, (160, 105, 20), pts, width=1)


def draw_board(screen, board_x, board_y, cell_size, font):
    board_px = cell_size * 10

    outer_frame = pygame.Rect(board_x - 8, board_y - 8, board_px + 16, board_px + 16)
    inner_frame = pygame.Rect(board_x - 3, board_y - 3, board_px + 6, board_px + 6)
    pygame.draw.rect(screen, (16, 20, 34), outer_frame, border_radius=10)
    pygame.draw.rect(screen, (214, 168, 74), outer_frame, width=3, border_radius=10)
    pygame.draw.rect(screen, (118, 92, 42), inner_frame, width=2, border_radius=6)

    slate_a = (34, 42, 64)
    slate_b = (26, 33, 52)
    ladder_glow = (34, 58, 72)
    slide_glow = (54, 34, 70)
    gold_tile = (196, 142, 42)

    for square in range(1, 101):
        x, y = get_square_pos(square, board_x, board_y, cell_size)
        row_from_bottom = (square - 1) // 10
        col_in_row = (square - 1) % 10
        is_even = (row_from_bottom + col_in_row) % 2 == 0

        if square in (1, 100):
            fill = gold_tile
            border_in = (252, 222, 130)
        elif square in LADDERS:
            fill = ladder_glow
            border_in = (95, 195, 225)
        elif square in SLIDES:
            fill = slide_glow
            border_in = (188, 105, 235)
        else:
            fill = slate_a if is_even else slate_b
            border_in = (52, 64, 94)

        tile_rect = pygame.Rect(x + 1, y + 1, cell_size - 2, cell_size - 2)
        pygame.draw.rect(screen, fill, tile_rect, border_radius=5)
        pygame.draw.rect(screen, border_in, tile_rect, width=1, border_radius=5)

        if square == 1:
            pygame.draw.circle(screen, (245, 205, 95), tile_rect.center, cell_size // 2 - 6, width=2)
            lbl = font.render("INICIO", True, (255, 248, 220))
            screen.blit(lbl, lbl.get_rect(center=(tile_rect.centerx, tile_rect.centery + 7)))
            num_s = font.render("1", True, (255, 245, 200))
            screen.blit(num_s, num_s.get_rect(center=(tile_rect.centerx, tile_rect.centery - 9)))
        elif square == 100:
            _draw_crown(screen, tile_rect.centerx, tile_rect.y + 15)
            num_s = font.render("100", True, (255, 250, 225))
            screen.blit(num_s, num_s.get_rect(center=(tile_rect.centerx, tile_rect.y + 35)))
        else:
            num_str = str(square)
            sh_s = font.render(num_str, True, (10, 12, 20))
            fg_s = font.render(num_str, True, (232, 236, 248))
            screen.blit(sh_s, (x + 6, y + 4))
            screen.blit(fg_s, (x + 5, y + 3))

            if square in (20, 40, 60, 80):
                pts = [(x + 4, y + cell_size - 11), (x + 10, y + cell_size - 7), (x + 4, y + cell_size - 3)]
                pygame.draw.polygon(screen, (218, 174, 78), pts)
            elif square in (11, 31, 51, 71, 91):
                pts = [
                    (x + cell_size - 4, y + cell_size - 11),
                    (x + cell_size - 10, y + cell_size - 7),
                    (x + cell_size - 4, y + cell_size - 3),
                ]
                pygame.draw.polygon(screen, (218, 174, 78), pts)

    for start_sq, end_sq in LADDERS.items():
        s_pos = get_square_center(start_sq, board_x, board_y, cell_size)
        e_pos = get_square_center(end_sq, board_x, board_y, cell_size)
        _draw_golden_ladder(screen, s_pos, e_pos)

    for start_sq, end_sq in SLIDES.items():
        s_pos = get_square_center(start_sq, board_x, board_y, cell_size)
        e_pos = get_square_center(end_sq, board_x, board_y, cell_size)
        _draw_arcane_serpent(screen, s_pos, e_pos)