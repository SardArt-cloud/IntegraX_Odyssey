from collections import deque
import math
from pathlib import Path
import sys
import pygame

_IMAGE_CACHE = {}
_MAX_CACHE_ENTRIES = 128

_DEFAULT_LOGO_KEYS = {
    "fire": "logo_primitivas",
    "water": "logo_exponencial",
    "nature": "logo_integralia",
    "cosmos": "logo_infinito",
}

_TO_BYTES = getattr(pygame.image, "tobytes", pygame.image.tostring)
_FROM_BYTES = getattr(pygame.image, "frombytes", pygame.image.fromstring)


def _store_cache(key, value):
    if len(_IMAGE_CACHE) >= _MAX_CACHE_ENTRIES:
        _IMAGE_CACHE.clear()
    _IMAGE_CACHE[key] = value
    return value


def _get_image_dirs():
    roots = []
    if getattr(sys, "frozen", False):
        if hasattr(sys, "_MEIPASS"):
            roots.append(Path(sys._MEIPASS))
        exe_dir = Path(sys.executable).resolve().parent
        roots.append(exe_dir)
        roots.append(exe_dir / "_internal")
    roots.append(Path(__file__).resolve().parent.parent)
    roots.append(Path.cwd())

    dirs = []
    seen = set()
    for root in roots:
        for sub in (root / "assets" / "images", root / "assets", root / "images"):
            try:
                resolved = sub.resolve()
            except OSError:
                resolved = sub
            if resolved not in seen and sub.is_dir():
                seen.add(resolved)
                dirs.append(sub)
    return dirs


def _find_image_file(stem_name):
    exts = (".png", ".jpg", ".jpeg", ".webp", ".ico")
    for base_dir in _get_image_dirs():
        for ext in exts:
            candidate = base_dir / f"{stem_name}{ext}"
            if candidate.exists():
                return candidate
        target_lower = Path(stem_name).name.lower()
        try:
            for item in base_dir.iterdir():
                if item.is_file() and item.stem.lower() == target_lower and item.suffix.lower() in exts:
                    return item
        except OSError:
            pass
    return None


def has_image_file(stem_name):
    return _find_image_file(stem_name) is not None


def _smooth_downscale(surf, target_size):
    tw, th = max(1, int(target_size[0])), max(1, int(target_size[1]))
    cw, ch = surf.get_size()
    while cw > tw * 2 and ch > th * 2:
        cw = max(tw, cw // 2)
        ch = max(th, ch // 2)
        surf = pygame.transform.smoothscale(surf, (cw, ch))
    if (cw, ch) != (tw, th):
        surf = pygame.transform.smoothscale(surf, (tw, th))
    return surf


def load_cropped_image(stem_name, size, fallback_color=(90, 110, 160)):
    cache_key = ("crop", stem_name, size)
    if cache_key in _IMAGE_CACHE:
        return _IMAGE_CACHE[cache_key]

    target_w, target_h = size
    file_path = _find_image_file(stem_name)

    if file_path is not None:
        raw = pygame.image.load(str(file_path)).convert_alpha()
        rw, rh = raw.get_size()

        scale = max(target_w / rw, target_h / rh)
        scaled_w, scaled_h = int(rw * scale), int(rh * scale)
        scaled = _smooth_downscale(raw, (scaled_w, scaled_h))

        crop_x = (scaled_w - target_w) // 2
        crop_y = max(0, int((scaled_h - target_h) * 0.22))
        surf = pygame.Surface((target_w, target_h), pygame.SRCALPHA)
        surf.blit(scaled, (-crop_x, -crop_y))
    else:
        surf = pygame.Surface((target_w, target_h), pygame.SRCALPHA)
        for y in range(target_h):
            factor = 0.35 + 0.65 * (1 - y / max(1, target_h))
            col = (
                min(255, int(fallback_color[0] * factor)),
                min(255, int(fallback_color[1] * factor)),
                min(255, int(fallback_color[2] * factor)),
            )
            pygame.draw.line(surf, col, (0, y), (target_w, y))

    return _store_cache(cache_key, surf)


def load_circular_avatar(stem_name, diameter, border_color=(218, 178, 85)):
    cache_key = ("circle", stem_name, diameter, border_color)
    if cache_key in _IMAGE_CACHE:
        return _IMAGE_CACHE[cache_key]

    base = load_cropped_image(stem_name, (diameter, diameter), border_color)
    mask = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), (diameter // 2, diameter // 2), diameter // 2)

    avatar = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
    avatar.blit(base, (0, 0))
    avatar.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.circle(avatar, border_color, (diameter // 2, diameter // 2), diameter // 2, 2)

    return _store_cache(cache_key, avatar)


def _get_elliptical_feather_mask(size):
    cache_key = ("ellipse_feather", size)
    if cache_key in _IMAGE_CACHE:
        return _IMAGE_CACHE[cache_key]

    w, h = size
    mask = pygame.Surface(size, pygame.SRCALPHA)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    rx, ry = max(1.0, w / 2.0), max(1.0, h / 2.0)
    fade_start = 0.88

    for y in range(h):
        dy = (y - cy) / ry
        for x in range(w):
            dx = (x - cx) / rx
            dist = (abs(dx) ** 3.0 + abs(dy) ** 3.0) ** (1.0 / 3.0)
            if dist <= fade_start:
                alpha = 255
            elif dist >= 1.0:
                alpha = 0
            else:
                t = (dist - fade_start) / (1.0 - fade_start)
                alpha = int(255 * 0.5 * (1.0 + math.cos(math.pi * t)))
            mask.set_at((x, y), (255, 255, 255, alpha))

    return _store_cache(cache_key, mask)


def _strip_white_border_region(surf):
    w, h = surf.get_size()
    visited = bytearray(w * h)
    queue = deque()

    def _is_white_bg(px):
        r, g, b, _ = px
        c_min = min(r, g, b)
        return c_min >= 212 and (max(r, g, b) - c_min) <= 42

    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx] and _is_white_bg(surf.get_at((x, y))):
                visited[idx] = 1
                queue.append((x, y))
    for y in range(1, h - 1):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx] and _is_white_bg(surf.get_at((x, y))):
                visited[idx] = 1
                queue.append((x, y))

    border_neighbors = set()
    while queue:
        cx, cy = queue.popleft()
        r, g, b, _ = surf.get_at((cx, cy))
        surf.set_at((cx, cy), (r, g, b, 0))
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                n_idx = ny * w + nx
                if not visited[n_idx]:
                    if _is_white_bg(surf.get_at((nx, ny))):
                        visited[n_idx] = 1
                        queue.append((nx, ny))
                    else:
                        border_neighbors.add((nx, ny))

    halo_ring = set(border_neighbors)
    for bx, by in border_neighbors:
        for nx, ny in ((bx - 1, by), (bx + 1, by), (bx, by - 1), (bx, by + 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny * w + nx]:
                halo_ring.add((nx, ny))

    for hx, hy in halo_ring:
        r, g, b, a = surf.get_at((hx, hy))
        c_min = min(r, g, b)
        sat = max(r, g, b) - c_min
        if c_min > 150 and sat < 115:
            w_frac = min(0.96, (c_min - 150) / 105.0)
            new_a = int(a * (1.0 - w_frac))
            keep = max(0.06, 1.0 - w_frac)
            nr = max(0, min(255, int((r - 255 * w_frac) / keep)))
            ng = max(0, min(255, int((g - 255 * w_frac) / keep)))
            nb = max(0, min(255, int((b - 255 * w_frac) / keep)))
            surf.set_at((hx, hy), (nr, ng, nb, new_a))


def _key_black_background(surf):
    raw = bytearray(_TO_BYTES(surf, "RGBA"))
    for i in range(0, len(raw), 4):
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        m = r if r >= g else g
        if b > m:
            m = b

        if m <= 10:
            raw[i + 3] = 0
        elif m < 78:
            alpha = (m - 10) * 255 // 68
            inv_a = max(48, alpha)
            raw[i] = min(255, (r * 165 // inv_a) + (r * 90 // 255))
            raw[i + 1] = min(255, (g * 165 // inv_a) + (g * 90 // 255))
            raw[i + 2] = min(255, (b * 165 // inv_a) + (b * 90 // 255))
            raw[i + 3] = alpha

    return _FROM_BYTES(bytes(raw), surf.get_size(), "RGBA").convert_alpha()


def _prepare_clean_cutout(stem_name, prefer_black_key=False):
    cache_key = ("cutout_clean", stem_name, prefer_black_key)
    if cache_key in _IMAGE_CACHE:
        return _IMAGE_CACHE[cache_key]

    file_path = _find_image_file(stem_name)
    if file_path is None:
        return None

    surf = pygame.image.load(str(file_path)).convert_alpha()
    rw, rh = surf.get_size()
    if max(rw, rh) > 960:
        scale = 960.0 / max(rw, rh)
        surf = pygame.transform.smoothscale(surf, (max(1, int(rw * scale)), max(1, int(rh * scale))))

    w, h = surf.get_size()
    edge_samples = (
        (0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
        (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2),
    )
    has_native_alpha = min(surf.get_at(pt).a for pt in edge_samples) < 200

    if not has_native_alpha:
        white_edges = sum(1 for pt in edge_samples if min(surf.get_at(pt)[:3]) >= 212)
        black_edges = sum(1 for pt in edge_samples if max(surf.get_at(pt)[:3]) <= 26)

        if white_edges >= 3:
            _strip_white_border_region(surf)
        elif black_edges >= 5 or prefer_black_key:
            surf = _key_black_background(surf)

    bbox = surf.get_bounding_rect(min_alpha=16)
    if bbox.width > 0 and bbox.height > 0:
        surf = surf.subsurface(bbox).copy()

    cw, ch = surf.get_size()
    corners = ((0, 0), (cw - 1, 0), (0, ch - 1), (cw - 1, ch - 1))
    if min(surf.get_at(pt).a for pt in corners) > 225:
        surf.blit(_get_elliptical_feather_mask((cw, ch)), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    return _store_cache(cache_key, surf)


def load_emblem_image(stem_name, box_size, prefer_black_key=False):
    if isinstance(box_size, int):
        max_w, max_h = max(12, box_size), max(12, box_size)
    else:
        max_w, max_h = max(12, int(box_size[0])), max(12, int(box_size[1]))

    cache_key = ("emblem_scaled", stem_name, (max_w, max_h), prefer_black_key)
    if cache_key in _IMAGE_CACHE:
        return _IMAGE_CACHE[cache_key]

    clean_surf = _prepare_clean_cutout(stem_name, prefer_black_key=prefer_black_key)
    if clean_surf is None:
        return None

    cw, ch = clean_surf.get_size()
    scale = min(max_w / max(1, cw), max_h / max(1, ch))
    target_size = (max(1, int(round(cw * scale))), max(1, int(round(ch * scale))))
    scaled = _smooth_downscale(clean_surf, target_size)

    return _store_cache(cache_key, scaled)


def load_game_logo(max_size=(140, 88)):
    return load_emblem_image("logo_game", max_size, prefer_black_key=True)


def load_app_icon(size=64):
    icon_surf = pygame.Surface((size, size), pygame.SRCALPHA)

    if has_image_file("app_icon"):
        custom = load_emblem_image("app_icon", (size, size), prefer_black_key=True)
        if custom is not None:
            icon_surf.blit(custom, custom.get_rect(center=(size // 2, size // 2)))
            return icon_surf

    clean_logo = _prepare_clean_cutout("logo_game", prefer_black_key=True)
    if clean_logo is not None:
        cw, ch = clean_logo.get_size()
        if cw > ch * 1.25:
            side = min(cw, max(16, int(ch * 0.56)))
            crop_rect = pygame.Rect((cw - side) // 2, 0, side, side)
            crest = clean_logo.subsurface(crop_rect).copy()
        else:
            crest = clean_logo

        cw2, ch2 = crest.get_size()
        scale = min(size / max(1, cw2), size / max(1, ch2))
        scaled = _smooth_downscale(crest, (max(1, int(cw2 * scale)), max(1, int(ch2 * scale))))
        icon_surf.blit(scaled, scaled.get_rect(center=(size // 2, size // 2)))
        return icon_surf

    c = size // 2
    pygame.draw.circle(icon_surf, (18, 28, 52), (c, c), c - 2)
    pygame.draw.circle(icon_surf, (238, 192, 88), (c, c), c - 3, width=3)
    star_outer = [
        (c, 5), (c + 8, c - 8), (size - 5, c), (c + 8, c + 8),
        (c, size - 5), (c - 8, c + 8), (5, c), (c - 8, c - 8),
    ]
    pygame.draw.polygon(icon_surf, (92, 200, 255), star_outer)
    pygame.draw.polygon(icon_surf, (248, 214, 118), star_outer, width=2)
    return icon_surf


def load_rounded_card_bg(stem_name, size, border_radius=16, veil_alpha=182):
    quantized_size = (size[0], ((size[1] + 3) // 4) * 4)
    cache_key = ("card_bg", stem_name, quantized_size, border_radius, veil_alpha)
    if cache_key in _IMAGE_CACHE:
        cached = _IMAGE_CACHE[cache_key]
        return pygame.transform.smoothscale(cached, size) if quantized_size != size else cached

    base = load_cropped_image(stem_name, quantized_size, (18, 24, 40)).copy()
    if veil_alpha > 0:
        veil = pygame.Surface(quantized_size, pygame.SRCALPHA)
        veil.fill((10, 14, 26, veil_alpha))
        base.blit(veil, (0, 0))

    mask = pygame.Surface(quantized_size, pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=border_radius)
    base.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    _store_cache(cache_key, base)
    return pygame.transform.smoothscale(base, size) if quantized_size != size else base


def draw_faction_emblem(surface, symbol_key, center, radius, color, logo_key=None, max_size=None):
    resolved_key = logo_key or _DEFAULT_LOGO_KEYS.get(symbol_key)
    if resolved_key:
        target_box = max_size if max_size is not None else (radius * 2, radius * 2)
        emblem_surf = load_emblem_image(resolved_key, target_box)
        if emblem_surf is not None:
            surface.blit(emblem_surf, emblem_surf.get_rect(center=center))
            return

    cx, cy = center
    if symbol_key == "fire":
        pts = [(cx, cy - radius), (cx + radius - 2, cy + 3), (cx, cy + radius), (cx - radius + 2, cy + 3)]
        pygame.draw.polygon(surface, color, pts, width=2)
        pygame.draw.circle(surface, color, (cx, cy + 2), max(2, radius // 3))
    elif symbol_key == "water":
        pygame.draw.circle(surface, color, (cx, cy), radius, width=2)
        pygame.draw.line(surface, color, (cx, cy - radius + 2), (cx, cy + radius - 2), 2)
    elif symbol_key == "nature":
        pygame.draw.circle(surface, color, (cx, cy), radius - 1, width=2)
        pygame.draw.polygon(
            surface,
            color,
            [(cx, cy - radius + 2), (cx + radius // 2, cy), (cx, cy + radius - 2), (cx - radius // 2, cy)],
            width=2,
        )
    else:
        pygame.draw.circle(surface, color, (cx, cy), radius, width=2)
        pygame.draw.circle(surface, color, (cx, cy), max(2, radius // 3))