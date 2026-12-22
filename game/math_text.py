import re
import pygame

_NON_MATH_WORDS = {
    "la", "el", "los", "las", "un", "una", "su", "del", "al",
    "linea", "línea", "traves", "través", "valor", "funcion", "función",
}

_MATH_FUNCS = {
    "sen", "sin", "cos", "tan", "sec", "csc", "cot", "ln", "log", "exp",
}

_INLINE_UNIT_PAIRS = {
    ("y", "o"), ("km", "h"), ("m", "s"), ("cm", "s"), ("rad", "s"),
    ("l", "min"), ("l", "h"), ("m", "min"), ("kg", "m"),
}

_FRAC_FONT_CACHE = {}


def _get_frac_fonts(fonts):
    base_h = fonts[0].get_height()
    if base_h not in _FRAC_FONT_CACHE:
        frac_pt = max(13, int(round(base_h * 0.65)))
        script_pt = max(11, int(round(frac_pt * 0.75)))
        sym_pt = max(16, int(round(frac_pt * 1.18)))
        _FRAC_FONT_CACHE[base_h] = (
            pygame.font.SysFont("segoeui", frac_pt),
            pygame.font.SysFont("segoeui", script_pt, bold=True),
            pygame.font.SysFont("segoeui", sym_pt),
        )
    return _FRAC_FONT_CACHE[base_h]


def _is_math_bound(token):
    clean = token.strip("()[]")
    if not clean or clean.lower() in _NON_MATH_WORDS:
        return False
    if len(clean) == 1:
        return True
    if any(ch in clean for ch in "0123456789+-*/^_πθρ∞="):
        return True
    if clean.lower() in ("pi", "inf", "oo"):
        return True
    return len(clean) <= 2


def _compact_script_parens(text):
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] in ("^", "_") and i + 1 < n and text[i + 1] == "(":
            marker = text[i]
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if text[j] == "(":
                    depth += 1
                elif text[j] == ")":
                    depth -= 1
                j += 1
            if depth == 0:
                inner = text[i + 2 : j - 1]
                inner = inner.replace(" * ", "·").replace("*", "·").replace(" ", "")
                out.append(f"{marker}({inner})")
                i = j
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _find_matching_backward(s, close_pos):
    close_ch = s[close_pos]
    open_ch = "(" if close_ch == ")" else "["
    depth = 1
    p = close_pos - 1
    while p >= 0:
        if s[p] == close_ch:
            depth += 1
        elif s[p] == open_ch:
            depth -= 1
            if depth == 0:
                return p
        p -= 1
    return -1


def _find_matching_forward(s, open_pos):
    open_ch = s[open_pos]
    close_ch = ")" if open_ch == "(" else "]"
    depth = 1
    p = open_pos + 1
    n = len(s)
    while p < n:
        if s[p] == open_ch:
            depth += 1
        elif s[p] == close_ch:
            depth -= 1
            if depth == 0:
                return p
        p += 1
    return -1


def _strip_outer_group(expr):
    expr = expr.strip()
    if len(expr) >= 3 and (expr[0], expr[-1]) in (("(", ")"), ("[", "]")):
        if _find_matching_forward(expr, 0) == len(expr) - 1:
            return expr[1:-1].strip()
    return expr


def _is_protected_slash(s, slash_idx):
    last_open = s.rfind("⟦", 0, slash_idx)
    if last_open != -1 and s.find("⟧", last_open, slash_idx) == -1:
        return True

    stack = []
    for idx in range(slash_idx):
        ch = s[idx]
        if ch == "(":
            is_script = idx > 0 and s[idx - 1] in ("^", "_")
            stack.append(is_script)
        elif ch == ")" and stack:
            stack.pop()
    if any(stack):
        return True

    if (
        slash_idx > 0
        and slash_idx + 1 < len(s)
        and s[slash_idx - 1] != " "
        and s[slash_idx + 1] != " "
    ):
        l_i = slash_idx - 1
        while l_i >= 0 and s[l_i].isalpha():
            l_i -= 1
        r_i = slash_idx + 1
        while r_i < len(s) and s[r_i].isalpha():
            r_i += 1
        left_w = s[l_i + 1 : slash_idx].lower()
        right_w = s[slash_idx + 1 : r_i].lower()

        if (left_w, right_w) in _INLINE_UNIT_PAIRS:
            return True
        if left_w in ("m", "cm", "km") and right_w == "s" and r_i < len(s) and s[r_i] == "^":
            return True
        if (
            len(left_w) >= 3
            and len(right_w) >= 3
            and left_w not in _MATH_FUNCS
            and right_w not in _MATH_FUNCS
        ):
            return True

    return False


def _has_top_level_slash(expr):
    depth_script = 0
    for idx, ch in enumerate(expr):
        if ch == "(" and idx > 0 and expr[idx - 1] in ("^", "_"):
            depth_script += 1
        elif ch == ")" and depth_script > 0:
            depth_script -= 1
        elif ch == "/" and depth_script == 0:
            return True
    return False


def _extract_numerator(s, slash_idx):
    k = slash_idx - 1
    while k >= 0 and s[k] == " ":
        k -= 1
    if k < 0:
        return None
    l_end = k

    stop_chars = set(" +=<>,;:?¿!¡⟦⟧")
    p = l_end
    while p >= 0:
        ch = s[p]
        if ch in (")", "]"):
            open_pos = _find_matching_backward(s, p)
            if open_pos == -1:
                break
            p = open_pos - 1
            continue
        if ch == "|":
            if p == l_end:
                prev_bar = s.rfind("|", 0, p)
                if prev_bar != -1 and not any(c in stop_chars for c in s[prev_bar + 1 : p]):
                    p = prev_bar - 1
                    continue
            break
        if ch in ("(", "["):
            break
        if ch == "-":
            if p > 0 and s[p - 1] == "^":
                p -= 1
                continue
            break
        if ch in stop_chars:
            break
        p -= 1

    l_start = p + 1
    if l_start > l_end:
        return None
    return l_start, l_end + 1


def _extract_denominator(s, slash_idx):
    n = len(s)
    k = slash_idx + 1
    while k < n and s[k] == " ":
        k += 1
    if k >= n:
        return None
    r_start = k

    stop_chars = set(" +=<>,;:?¿!¡⟦⟧")
    p = r_start
    while p < n:
        ch = s[p]
        if ch in ("(", "["):
            close_pos = _find_matching_forward(s, p)
            if close_pos == -1:
                break
            p = close_pos + 1
            continue
        if ch == "|":
            if p == r_start:
                next_bar = s.find("|", p + 1)
                if next_bar != -1:
                    p = next_bar + 1
                    continue
            break
        if ch in (")", "]"):
            break
        if ch in ("+", "-"):
            if p == r_start or (p > r_start and s[p - 1] == "^"):
                p += 1
                continue
            break
        if ch in stop_chars:
            break
        if ch == ".":
            if p + 1 < n and s[p + 1].isdigit():
                p += 1
                continue
            break
        p += 1

    r_end = p
    if r_end <= r_start:
        return None
    return r_start, r_end


def _convert_fractions(text):
    s = text
    search_from = 0
    while True:
        slash_idx = s.find("/", search_from)
        if slash_idx == -1:
            break

        if _is_protected_slash(s, slash_idx):
            search_from = slash_idx + 1
            continue

        num_span = _extract_numerator(s, slash_idx)
        den_span = _extract_denominator(s, slash_idx)
        if not num_span or not den_span:
            search_from = slash_idx + 1
            continue

        l_start, l_end = num_span
        r_start, r_end = den_span
        num_clean = _strip_outer_group(s[l_start:l_end])
        den_clean = _strip_outer_group(s[r_start:r_end])

        if not num_clean or not den_clean or _has_top_level_slash(den_clean):
            search_from = slash_idx + 1
            continue

        rep_start, rep_end = l_start, r_end
        if (
            rep_start > 0
            and rep_end < len(s)
            and (s[rep_start - 1], s[rep_end]) in (("(", ")"), ("[", "]"))
        ):
            prev_ch = s[rep_start - 2] if rep_start >= 2 else " "
            next_ch = s[rep_end + 1] if rep_end + 1 < len(s) else " "
            if not (prev_ch.isalnum() or prev_ch in "√_θπρ") and next_ch not in ("^", "_"):
                rep_start -= 1
                rep_end += 1

        frac_token = f"⟦FRAC:{num_clean}¦{den_clean}⟧"
        s = s[:rep_start] + frac_token + s[rep_end:]
        search_from = rep_start + len(frac_token)

    return s


def prepare_math_string(text, allow_fractions=True):
    s = text

    word_rules = [
        (r"\braíz\s+cuadrada\s+de\b", "√"),
        (r"\braíz\s+de\b", "√"),
        (r"\braíz\b", "√"),
        (r"\btheta\b", "θ"),
        (r"\brho\b", "ρ"),
        (r"\bpi\b", "π"),
        (r"\bSigma\b", "Σ"),
        (r"\bDelta\s*x\b", "Δx"),
        (r"\bQ0\b", "Q_0"),
        (r"\bP0\b", "P_0"),
    ]
    for pattern, repl in word_rules:
        s = re.sub(pattern, repl, s)

    def _replace_def_int(match):
        low, high = match.group(1), match.group(2)
        if _is_math_bound(low) and _is_math_bound(high):
            low_c = low.replace("*", "·")
            high_c = high.replace("*", "·")
            return f"⟦INT:{low_c}:{high_c}⟧"
        return match.group(0)

    s = re.sub(
        r"\b(?:la\s+)?[Ii]ntegral(?:\s+definida)?\s+(?:desde|de)\s+([^\s,;:]+)\s+(?:hasta|a)\s+([^\s,;:]+)\s+de\b",
        _replace_def_int,
        s,
    )
    s = re.sub(
        r"\b(?:la\s+)?[Ii]ntegral(?:\s+definida)?\s+entre\s+([^\s,;:]+)\s+y\s+([^\s,;:]+)\s+de\b",
        _replace_def_int,
        s,
    )

    def _replace_def_sum(match):
        low, high = match.group(1).replace("*", "·"), match.group(2).replace("*", "·")
        return f"⟦SUM:{low}:{high}⟧"

    s = re.sub(
        r"\b(?:la\s+)?[Ss]umatoria\s+desde\s+([^\s,;:]+)\s+hasta\s+([^\s,;:]+)\s+de\b",
        _replace_def_sum,
        s,
    )

    indef_rules = [
        (r"\bla\s+integral\s+indefinida\s+de\b", "∫"),
        (r"\b[Ii]ntegral\s+indefinida\s+de\b", "∫"),
        (r"\bla\s+integral\s+de\b", "∫"),
        (r"\b[Ii]ntegral\s+de\b", "∫"),
        (r"\bsumatoria\s+de\b", "∑"),
    ]
    for pattern, repl in indef_rules:
        s = re.sub(pattern, repl, s)

    s = _compact_script_parens(s)
    s = s.replace("<=", "≤").replace(">=", "≥").replace("->", "→")
    s = s.replace(" * ", " · ").replace("*", "·")

    if allow_fractions and "/" in s:
        s = _convert_fractions(s)

    return s


def _split_preserving_tokens(text):
    words = []
    buf = []
    in_tok = 0
    for ch in text:
        if ch == "⟦":
            in_tok += 1
            buf.append(ch)
        elif ch == "⟧":
            in_tok = max(0, in_tok - 1)
            buf.append(ch)
        elif ch == " " and in_tok == 0:
            if buf:
                words.append("".join(buf))
                buf.clear()
        else:
            buf.append(ch)
    if buf:
        words.append("".join(buf))
    return words


def parse_word_segments(word):
    segments = []
    buf = []
    i = 0
    n = len(word)

    def flush_buf():
        if buf:
            segments.append(("normal", "".join(buf)))
            buf.clear()

    while i < n:
        if word[i] == "⟦":
            end_idx = word.find("⟧", i)
            if end_idx != -1:
                inside = word[i + 1 : end_idx]
                if inside.startswith("FRAC:") and "¦" in inside:
                    num_str, den_str = inside[5:].split("¦", 1)
                    flush_buf()
                    segments.append(("frac", parse_word_segments(num_str), parse_word_segments(den_str)))
                    i = end_idx + 1
                    continue
                parts = inside.split(":")
                if len(parts) == 3 and parts[0] in ("INT", "SUM"):
                    flush_buf()
                    sym_char = "∫" if parts[0] == "INT" else "∑"
                    segments.append(("lim", sym_char, parts[1], parts[2]))
                    i = end_idx + 1
                    continue

        ch = word[i]
        if ch in ("^", "_") and i + 1 < n:
            mode = "sup" if ch == "^" else "sub"
            if word[i + 1] == "(":
                depth = 1
                j = i + 2
                while j < n and depth > 0:
                    if word[j] == "(":
                        depth += 1
                    elif word[j] == ")":
                        depth -= 1
                    j += 1
                if depth == 0:
                    inner = word[i + 2 : j - 1]
                    if inner:
                        flush_buf()
                        segments.append((mode, inner))
                        i = j
                        continue
            else:
                j = i + 1
                if j < n and word[j] in ("+", "-") and mode == "sup":
                    j += 1
                start_alnum = j
                while j < n and (word[j].isalnum() or word[j] in "θπρ"):
                    j += 1
                if j > start_alnum:
                    flush_buf()
                    segments.append((mode, word[i + 1 : j]))
                    i = j
                    continue

        if ch in ("∫", "∑", "√"):
            flush_buf()
            segments.append(("sym", ch))
            i += 1
            continue

        buf.append(ch)
        i += 1

    flush_buf()
    return segments


def _measure_fraction_metrics(frac_seg, fonts):
    _, num_segs, den_segs = frac_seg
    base_h = fonts[0].get_height()
    axis_offset = int(base_h * 0.53)

    frac_fonts = _get_frac_fonts(fonts)
    f_base_h = frac_fonts[0].get_height()

    num_w, num_top, num_bot = _measure_inline_run(num_segs, frac_fonts)
    den_w, den_top, den_bot = _measure_inline_run(den_segs, frac_fonts)

    bar_w = max(num_w, den_w, 10) + 8
    total_w = bar_w + 6

    num_rel_y = axis_offset - 2 - f_base_h - num_bot
    den_rel_y = axis_offset + 2 + den_top

    top_ext = max(0, -(num_rel_y - num_top))
    bot_ext = max(0, (den_rel_y + f_base_h + den_bot) - base_h)
    return total_w, bar_w, num_w, den_w, num_bot, den_top, top_ext, bot_ext


def _measure_inline_run(segments, fonts):
    base_font, script_font, sym_font = fonts
    base_h = base_font.get_height()
    sup_offset = -max(4, int(base_h * 0.23))
    sub_offset = max(5, int(base_h * 0.29))

    width = 0
    top_ext = 0
    bot_ext = 0

    for seg in segments:
        kind = seg[0]
        if kind == "normal":
            width += base_font.size(seg[1])[0]
        elif kind == "sup":
            width += script_font.size(seg[1])[0] + 1
            top_ext = max(top_ext, -sup_offset)
        elif kind == "sub":
            width += script_font.size(seg[1])[0] + 1
            bot_ext = max(bot_ext, max(0, sub_offset + script_font.get_height() - base_h))
        elif kind == "sym":
            sw, sh = sym_font.size(seg[1])
            width += sw + 1
            up = max(1, (sh - base_h) // 2)
            top_ext = max(top_ext, up)
            bot_ext = max(bot_ext, max(0, sh - up - base_h))
        elif kind == "lim":
            sw, _ = sym_font.size(seg[1])
            lim_w = max(script_font.size(seg[2])[0], script_font.size(seg[3])[0])
            width += sw + lim_w + 4
            top_ext = max(top_ext, -sup_offset + 2)
            bot_ext = max(bot_ext, max(0, sub_offset + 1 + script_font.get_height() - base_h))
        elif kind == "frac":
            fw, _, _, _, _, _, f_top, f_bot = _measure_fraction_metrics(seg, fonts)
            width += fw
            top_ext = max(top_ext, f_top)
            bot_ext = max(bot_ext, f_bot)

    return width, top_ext, bot_ext


def measure_segments(segments, fonts):
    return _measure_inline_run(segments, fonts)[0]


def _get_line_metrics(line, fonts, min_line_height):
    base_h = fonts[0].get_height()
    top_ext = 0
    bot_ext = 0
    for segs, _ in line:
        _, s_top, s_bot = _measure_inline_run(segs, fonts)
        top_ext = max(top_ext, s_top)
        bot_ext = max(bot_ext, s_bot)

    ink_h = top_ext + base_h + bot_ext
    gap = max(4, min_line_height - base_h)
    step_h = max(min_line_height, ink_h + gap)
    return top_ext, ink_h, step_h


def _draw_inline_run(surface, segs, fonts, color, start_x, base_y):
    base_font, script_font, sym_font = fonts
    base_h = base_font.get_height()
    sup_offset = -max(4, int(base_h * 0.23))
    sub_offset = max(5, int(base_h * 0.29))
    axis_offset = int(base_h * 0.53)

    cur_x = start_x
    for seg in segs:
        kind = seg[0]
        if kind == "normal":
            surf = base_font.render(seg[1], True, color)
            surface.blit(surf, (cur_x, base_y))
            cur_x += surf.get_width()
        elif kind == "sup":
            surf = script_font.render(seg[1], True, color)
            surface.blit(surf, (cur_x, base_y + sup_offset))
            cur_x += surf.get_width() + 1
        elif kind == "sub":
            surf = script_font.render(seg[1], True, color)
            surface.blit(surf, (cur_x, base_y + sub_offset))
            cur_x += surf.get_width() + 1
        elif kind == "sym":
            surf = sym_font.render(seg[1], True, color)
            sym_y = base_y - max(1, (surf.get_height() - base_h) // 2)
            surface.blit(surf, (cur_x, sym_y))
            cur_x += surf.get_width() + 1
        elif kind == "lim":
            sym_surf = sym_font.render(seg[1], True, color)
            up_surf = script_font.render(seg[3], True, color)
            low_surf = script_font.render(seg[2], True, color)

            sym_y = base_y - max(2, (sym_surf.get_height() - base_h) // 2)
            surface.blit(sym_surf, (cur_x, sym_y))
            lim_x = cur_x + sym_surf.get_width() + 1
            surface.blit(up_surf, (lim_x, base_y + sup_offset - 2))
            surface.blit(low_surf, (lim_x, base_y + sub_offset + 1))
            cur_x = lim_x + max(up_surf.get_width(), low_surf.get_width()) + 3
        elif kind == "frac":
            _, num_segs, den_segs = seg
            frac_fonts = _get_frac_fonts(fonts)
            f_base_h = frac_fonts[0].get_height()
            total_w, bar_w, num_w, den_w, num_bot, den_top, _, _ = _measure_fraction_metrics(seg, fonts)

            bar_x = cur_x + 3
            bar_y = base_y + axis_offset
            pygame.draw.line(surface, color, (bar_x, bar_y), (bar_x + bar_w, bar_y), 2)

            num_x = bar_x + (bar_w - num_w) // 2
            num_y = bar_y - 2 - f_base_h - num_bot
            _draw_inline_run(surface, num_segs, frac_fonts, color, num_x, num_y)

            den_x = bar_x + (bar_w - den_w) // 2
            den_y = bar_y + 2 + den_top
            _draw_inline_run(surface, den_segs, frac_fonts, color, den_x, den_y)

            cur_x += total_w

    return cur_x


def layout_math_lines(text, fonts, max_width, allow_fractions=True):
    base_font = fonts[0]
    space_w = base_font.size(" ")[0]
    prepared = prepare_math_string(text, allow_fractions=allow_fractions)
    raw_words = _split_preserving_tokens(prepared)

    lines = []
    current_line = []
    current_w = 0

    for w in raw_words:
        segs = parse_word_segments(w)
        w_px = measure_segments(segs, fonts)
        added_w = w_px if not current_line else (space_w + w_px)

        if current_w + added_w <= max_width or not current_line:
            current_line.append((segs, w_px))
            current_w += added_w
        else:
            lines.append(current_line)
            current_line = [(segs, w_px)]
            current_w = w_px

    if current_line:
        lines.append(current_line)

    return lines


def measure_math_block_height(lines, fonts, line_height=28, trim_last_gap=False):
    if not lines:
        return 0
    total = 0
    for idx, line in enumerate(lines):
        _, ink_h, step_h = _get_line_metrics(line, fonts, line_height)
        if trim_last_gap and idx == len(lines) - 1:
            total += max(fonts[0].get_height(), ink_h)
        else:
            total += step_h
    return total


def draw_math_lines(surface, lines, fonts, color, x, y, line_height=28):
    space_w = fonts[0].size(" ")[0]
    cur_y = y

    for line in lines:
        top_ext, _, step_h = _get_line_metrics(line, fonts, line_height)
        base_y = cur_y + top_ext
        cur_x = x

        for word_idx, (segs, _) in enumerate(line):
            if word_idx > 0:
                cur_x += space_w
            cur_x = _draw_inline_run(surface, segs, fonts, color, cur_x, base_y)

        cur_y += step_h

    return cur_y