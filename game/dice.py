import math
import random
import pygame

# Pares de caras
ADJACENT_FACES = {
    1: (2, 3),
    2: (1, 4),
    3: (1, 5),
    4: (2, 6),
    5: (3, 6),
    6: (4, 5),
}

# Coordenadas
PIP_LAYOUTS = {
    1: [(0.5, 0.5)],
    2: [(0.26, 0.26), (0.74, 0.74)],
    3: [(0.25, 0.25), (0.5, 0.5), (0.75, 0.75)],
    4: [(0.26, 0.26), (0.74, 0.26), (0.26, 0.74), (0.74, 0.74)],
    5: [(0.25, 0.25), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.75, 0.75)],
    6: [
        (0.26, 0.22), (0.74, 0.22),
        (0.26, 0.50), (0.74, 0.50),
        (0.26, 0.78), (0.74, 0.78),
    ],
}

def roll_dice():
    # Lanzamiento del dado de seis caras
    return random.randint(1, 6)

def _bilinear_quad_point(quad, u, v):
    # Interpola un punto dentro de una cada 3D
    p00, p10, p11, p01 = quad
    x = (
        (1 - u) * (1 - v) * p00[0]
        + u * (1 - v) * p10[0]
        + u * v * p11[0]
        + (1 - u) * v * p01[0]
    )
    y = (
        (1 - u) * (1 - v) * p00[1]
        + u * (1 - v) * p10[1]
        + u * v * p11[1]
        + (1 - u) * v * p01[1]
    )
    return int(x), int(y)

def _draw_face_pips(surface, quad, value, pip_color, radius, highlight_color=None):
    for u, v in PIP_LAYOUTS.get(value, []):
        px, py = _bilinear_quad_point(quad, u, v)
        if highlight_color:
            pygame.draw.circle(surface, highlight_color, (px + 1, py + 1), radius)
        pygame.draw.circle(surface, pip_color, (px, py), radius)

def draw_dice_3d(screen, center_pos, value, is_rolling=False, anim_progress=0.0, is_hovered=False):
    cx, cy = center_pos

    # Rebote y bamboleo cuando el dado gire
    bounce_y = 0
    wobble_x = 0
    tilt = 0.0
    if is_rolling:
        bounce_y = -int(abs(math.sin(anim_progress * math.pi * 2.0)) * 22)
        wobble_x = int(math.sin(anim_progress * math.pi * 6.0) * 6)
        tilt = math.sin(anim_progress * math.pi * 5.0) * 5.0

    # Halo mágico
    glow_surf = pygame.Surface((150, 150), pygame.SRCALPHA)
    base_alpha = 95 if (is_hovered or is_rolling) else 55
    for r, col in ((64, (110, 75, 235, base_alpha // 2)), (46, (130, 175, 255, base_alpha))):
        pygame.draw.circle(glow_surf, col, (75, 75), r)
    screen.blit(glow_surf, (cx - 75 + wobble_x, cy - 75 + bounce_y))

    # Sombra en el suelo
    shadow_w = max(36, 74 + bounce_y)
    shadow_rect = pygame.Rect(0, 0, shadow_w, 16)
    shadow_rect.center = (cx + wobble_x, cy + 46)
    shadow_surf = pygame.Surface((shadow_rect.width, shadow_rect.height), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surf, (6, 8, 16, 170), shadow_surf.get_rect())
    screen.blit(shadow_surf, shadow_rect.topleft)

    # Dimensiones del cubo
    dx = cx + wobble_x
    dy = cy + bounce_y + 6
    s = 28
    ox = int(16 + tilt * 0.6)
    oy = int(-14 + tilt * 0.3)

    f_tl = (dx - s, dy - s)
    f_tr = (dx + s, dy - s)
    f_br = (dx + s, dy + s)
    f_bl = (dx - s, dy + s)

    b_tl = (f_tl[0] + ox, f_tl[1] + oy)
    b_tr = (f_tr[0] + ox, f_tr[1] + oy)
    b_br = (f_br[0] + ox, f_br[1] + oy)

    front_quad = (f_tl, f_tr, f_br, f_bl)
    top_quad = (b_tl, b_tr, f_tr, f_tl)
    right_quad = (f_tr, b_tr, b_br, f_br)

    # Colores
    top_col = (232, 238, 255)
    front_col = (196, 208, 245) if not is_hovered else (212, 224, 255)
    right_col = (144, 158, 212)
    edge_col = (72, 62, 135)
    inner_shine = (250, 252, 255)

    pygame.draw.polygon(screen, top_col, top_quad)
    pygame.draw.polygon(screen, right_col, right_quad)
    pygame.draw.polygon(screen, front_col, front_quad)

    # Bordes
    pygame.draw.polygon(screen, edge_col, top_quad, width=2)
    pygame.draw.polygon(screen, edge_col, right_quad, width=2)
    pygame.draw.polygon(screen, edge_col, front_quad, width=2)
    pygame.draw.line(screen, inner_shine, f_tl, f_tr, 2)
    pygame.draw.line(screen, inner_shine, f_tl, f_bl, 2)

    top_val, right_val = ADJACENT_FACES.get(value, (2, 3))
    _draw_face_pips(screen, front_quad, value, (44, 34, 88), 5, (235, 240, 255))
    _draw_face_pips(screen, top_quad, top_val, (65, 55, 118), 3)
    _draw_face_pips(screen, right_quad, right_val, (52, 44, 98), 3)