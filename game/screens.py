import pygame
from game.assets import (
    draw_faction_emblem,
    has_image_file,
    load_circular_avatar,
    load_cropped_image,
    load_game_logo,
)

BG_DARK = (11, 15, 26)
PANEL_DARK = (18, 24, 40)
PANEL_ALT = (26, 34, 56)
GOLD = (219, 174, 79)
GOLD_BRIGHT = (246, 212, 122)
TEXT_MAIN = (240, 242, 248)
TEXT_MUTED = (175, 186, 208)


def draw_gold_frame(surface, rect, bg_color=PANEL_DARK, border_radius=12, border_w=2, alpha=None):
    if alpha is not None:
        panel_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(panel_surf, (*bg_color, alpha), panel_surf.get_rect(), border_radius=border_radius)
        surface.blit(panel_surf, rect.topleft)
    else:
        pygame.draw.rect(surface, bg_color, rect, border_radius=border_radius)

    pygame.draw.rect(surface, GOLD, rect, width=border_w, border_radius=border_radius)


def draw_gold_button(surface, rect, text, font, hovered, primary=False):
    if primary:
        bg = GOLD_BRIGHT if hovered else GOLD
        fg = (15, 18, 28)
        border = GOLD_BRIGHT
    else:
        bg = (36, 48, 76) if hovered else (20, 27, 44)
        fg = TEXT_MAIN
        border = GOLD_BRIGHT if hovered else (92, 108, 148)

    pygame.draw.rect(surface, bg, rect, border_radius=10)
    pygame.draw.rect(surface, border, rect, width=2, border_radius=10)
    if text:
        txt_surf = font.render(text, True, fg)
        surface.blit(txt_surf, txt_surf.get_rect(center=rect.center))


def draw_screen_background(screen, stem_name="bg_castle", veil_alpha=150):
    width, height = screen.get_size()
    bg_img = load_cropped_image(stem_name, (width, height), (18, 26, 48))
    screen.blit(bg_img, (0, 0))

    if veil_alpha > 0:
        veil = pygame.Surface((width, height), pygame.SRCALPHA)
        veil.fill((9, 13, 24, veil_alpha))
        screen.blit(veil, (0, 0))


def draw_home_screen(screen, fonts, home_buttons, mouse_pos):
    title_font, subtitle_font, _, small_font = fonts
    width, height = screen.get_size()

    has_custom_cover = has_image_file("bg_home")
    draw_screen_background(screen, "bg_home", veil_alpha=25 if has_custom_cover else 0)

    if not has_custom_cover:
        logo_surf = load_game_logo((340, 190))
        if logo_surf is not None:
            screen.blit(logo_surf, logo_surf.get_rect(center=(width // 2, 165)))
        else:
            t_surf = title_font.render("INTEGRAX ODYSSEY", True, GOLD_BRIGHT)
            screen.blit(t_surf, t_surf.get_rect(center=(width // 2, 150)))

    ver_surf = small_font.render("v1.0", True, GOLD_BRIGHT)
    screen.blit(ver_surf, (width - 48, 16))

    menu_panel = pygame.Rect(0, 0, 490, 190)
    menu_panel.center = (width // 2, height - 114)
    draw_gold_frame(screen, menu_panel, PANEL_DARK, border_radius=16, border_w=2, alpha=205)

    sub_surf = subtitle_font.render("La conquista del Núcleo Infinito", True, GOLD_BRIGHT)
    screen.blit(sub_surf, sub_surf.get_rect(center=(width // 2, menu_panel.y + 26)))

    lore_surf = small_font.render(
        "El equilibrio se ha fracturado. El destino del Dominio Integral está en tus manos.",
        True,
        TEXT_MUTED,
    )
    screen.blit(lore_surf, lore_surf.get_rect(center=(width // 2, menu_panel.y + 49)))

    labels = [
        ("NEW_GAME", "NUEVA PARTIDA", True),
        ("HOW_TO_PLAY", "CÓMO JUGAR", False),
        ("SETTINGS", "CONFIGURACIÓN", False),
    ]
    for key, label_text, is_primary in labels:
        rect = home_buttons[key]
        btn_font = subtitle_font if is_primary else small_font
        draw_gold_button(screen, rect, label_text, btn_font, rect.collidepoint(mouse_pos), is_primary)


def draw_how_to_play_screen(
    screen,
    fonts,
    back_rect,
    mouse_pos,
    hints_enabled=True,
    toggle_rect=None,
    is_settings=False,
    music_label="",
    music_rect=None,
    music_active=True,
):
    title_font, subtitle_font, body_font, small_font = fonts
    width, height = screen.get_size()
    draw_screen_background(screen, "bg_castle", veil_alpha=155)

    box = pygame.Rect(0, 0, 760, 520)
    box.center = (width // 2, height // 2)
    draw_gold_frame(screen, box, PANEL_DARK, border_radius=16, alpha=230)

    heading = "CONFIGURACIÓN DE PARTIDA" if is_settings else "CÓMO JUGAR"
    t_surf = title_font.render(heading, True, GOLD_BRIGHT)
    screen.blit(t_surf, t_surf.get_rect(center=(width // 2, box.y + 52)))

    if is_settings and toggle_rect is not None:
        desc = body_font.render("Ajusta el audio y las ayudas académicas durante la partida:", True, TEXT_MAIN)
        screen.blit(desc, desc.get_rect(center=(width // 2, box.y + 118)))

        status_txt = f"Pistas de clase (Tecla H): {'ACTIVADAS' if hints_enabled else 'DESACTIVADAS'}"
        draw_gold_button(
            screen, toggle_rect, status_txt, subtitle_font,
            toggle_rect.collidepoint(mouse_pos), primary=hints_enabled
        )

        if music_rect is not None:
            draw_gold_button(
                screen, music_rect, music_label, subtitle_font,
                music_rect.collidepoint(mouse_pos), primary=music_active
            )

        note = small_font.render(
            "Atajos globales: M silencia/activa la música · ESC regresa al menú principal.",
            True,
            TEXT_MUTED,
        )
        screen.blit(note, note.get_rect(center=(width // 2, box.y + 365)))
    else:
        rules = [
            "1. Lanza el dado en tu turno para avanzar hacia la casilla 100 (Núcleo Infinito).",
            "2. Al caer en una casilla, resuelve el ejercicio de Cálculo Integral para quedarte ahí.",
            "3. Si fallas, vuelves atrás y pierdes 1 vida. Al quedar sin vidas, retrocedes lo del dado.",
            "4. Una racha de 3 aciertos seguidos te da un impulso extra de +5 casillas.",
            "5. Las escaleras te suben si aciertas; las serpientes te hacen bajar si fallas en ellas.",
            "6. Necesitas caer con tiro exacto en la casilla 100 y acertar la pregunta final para ganar.",
        ]
        for idx, line in enumerate(rules):
            r_surf = body_font.render(line, True, TEXT_MAIN)
            screen.blit(r_surf, (box.x + 44, box.y + 118 + idx * 44))

    draw_gold_button(screen, back_rect, "VOLVER", subtitle_font, back_rect.collidepoint(mouse_pos), primary=False)


def draw_player_count_screen(screen, fonts, count_buttons, back_rect, mouse_pos):
    title_font, subtitle_font, body_font, _ = fonts
    width, height = screen.get_size()
    draw_screen_background(screen, "bg_castle", veil_alpha=145)

    box = pygame.Rect(0, 0, 720, 390)
    box.center = (width // 2, height // 2)
    draw_gold_frame(screen, box, PANEL_DARK, border_radius=16, alpha=225)

    t_surf = title_font.render("CANTIDAD DE JUGADORES", True, GOLD_BRIGHT)
    screen.blit(t_surf, t_surf.get_rect(center=(width // 2, box.y + 66)))

    sub = body_font.render("Elige cuántos líderes competirán en esta partida:", True, TEXT_MUTED)
    screen.blit(sub, sub.get_rect(center=(width // 2, box.y + 115)))

    for count, rect in count_buttons:
        draw_gold_button(screen, rect, f"{count} JUGADORES", subtitle_font, rect.collidepoint(mouse_pos), primary=True)

    draw_gold_button(screen, back_rect, "ATRÁS", subtitle_font, back_rect.collidepoint(mouse_pos), primary=False)


def draw_faction_select_screen(screen, fonts, factions, card_rects, chosen_indices, target_count, back_rect, mouse_pos):
    title_font, subtitle_font, body_font, small_font = fonts
    width, _ = screen.get_size()
    draw_screen_background(screen, "bg_castle", veil_alpha=155)

    current_slot = len(chosen_indices) + 1
    t_surf = title_font.render(f"JUGADOR {current_slot} DE {target_count}", True, GOLD_BRIGHT)
    screen.blit(t_surf, t_surf.get_rect(center=(width // 2, 42)))

    sub = body_font.render("Selecciona tu facción (no se pueden repetir entre jugadores):", True, TEXT_MAIN)
    screen.blit(sub, sub.get_rect(center=(width // 2, 76)))

    for idx, fac in enumerate(factions):
        rect = card_rects[idx]
        already_taken = idx in chosen_indices
        hovered = rect.collidepoint(mouse_pos) and not already_taken

        bg = (20, 24, 34) if already_taken else ((34, 44, 70) if hovered else PANEL_DARK)
        border_col = (70, 75, 92) if already_taken else (GOLD_BRIGHT if hovered else fac["color"])

        draw_gold_frame(screen, rect, bg, border_radius=12, border_w=3 if hovered else 2, alpha=230)
        pygame.draw.rect(screen, border_col, rect, width=3 if hovered else 2, border_radius=12)

        img_key = fac.get("image_key", "aurelia")
        sym_key = fac.get("symbol", "cosmos")
        logo_key = fac.get("logo_key")
        has_custom_logo = bool(logo_key and has_image_file(logo_key))
        desc_text = fac.get("description", f"Reliquia: {fac.get('relic', '')}")

        img_w, img_h = rect.width - 20, 174
        portrait = load_cropped_image(img_key, (img_w, img_h), fac["color"])
        img_pos = (rect.x + 10, rect.y + 10)
        screen.blit(portrait, img_pos)
        pygame.draw.rect(screen, border_col, pygame.Rect(img_pos[0], img_pos[1], img_w, img_h), width=1)

        if has_custom_logo:
            draw_faction_emblem(
                screen, sym_key, (rect.centerx, rect.y + 236), 48,
                fac["color"], logo_key=logo_key, max_size=(212, 102)
            )
            leader_surf = subtitle_font.render(fac["leader"], True, TEXT_MAIN if not already_taken else TEXT_MUTED)
            screen.blit(leader_surf, leader_surf.get_rect(center=(rect.centerx, rect.y + 302)))

            elem_surf = small_font.render(f"Elemento: {fac['element']}", True, fac["color"])
            screen.blit(elem_surf, elem_surf.get_rect(center=(rect.centerx, rect.y + 325)))
            desc_y = rect.y + 346
        else:
            draw_faction_emblem(screen, sym_key, (rect.x + 28, rect.y + 214), 16, fac["color"])
            leader_surf = subtitle_font.render(fac["leader"], True, TEXT_MAIN if not already_taken else TEXT_MUTED)
            screen.blit(leader_surf, (rect.x + 52, rect.y + 196))
            fac_surf = small_font.render(fac["faction_name"], True, fac["color"])
            screen.blit(fac_surf, (rect.x + 52, rect.y + 221))
            elem_surf = small_font.render(f"Elemento: {fac['element']}", True, TEXT_MUTED)
            screen.blit(elem_surf, (rect.x + 14, rect.y + 256))
            desc_y = rect.y + 286

        words = desc_text.split(" ")
        lines = []
        cur = ""
        for w in words:
            test = f"{cur} {w}".strip()
            if small_font.size(test)[0] <= rect.width - 28:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        for i, line in enumerate(lines[:3]):
            surf_l = small_font.render(line, True, (215, 220, 235))
            screen.blit(surf_l, (rect.x + 14, desc_y + i * 17))

        tag_rect = pygame.Rect(rect.x + 14, rect.bottom - 44, rect.width - 28, 32)
        if already_taken:
            owner_num = chosen_indices.index(idx) + 1
            pygame.draw.rect(screen, (45, 50, 65), tag_rect, border_radius=7)
            txt = small_font.render(f"ELEGIDO (JUGADOR {owner_num})", True, GOLD)
            screen.blit(txt, txt.get_rect(center=tag_rect.center))
        else:
            draw_gold_button(screen, tag_rect, "SELECCIONAR", small_font, hovered, primary=hovered)

    draw_gold_button(screen, back_rect, "ATRÁS", subtitle_font, back_rect.collidepoint(mouse_pos), primary=False)


def draw_initiative_screen(
    screen,
    fonts,
    players,
    rolls,
    current_roll_idx,
    contenders,
    tie_round,
    winner_idx,
    phase,
    active_rank_label,
    rank_positions,
    is_rolling,
    roll_btn_rect,
    start_btn_rect,
    back_rect,
    mouse_pos,
):
    title_font, subtitle_font, body_font, small_font = fonts
    width, _ = screen.get_size()
    draw_screen_background(screen, "bg_castle", veil_alpha=155)

    box = pygame.Rect(0, 0, 860, 470)
    box.center = (width // 2, 326)
    draw_gold_frame(screen, box, PANEL_DARK, border_radius=16, alpha=232)

    if phase == "TIEBREAK_PROMPT":
        header = f"DESEMPATE ({active_rank_label})"
    elif tie_round > 1:
        header = "RONDA DE DESEMPATE"
    else:
        header = "SORTEO DE TURNOS"

    t_surf = title_font.render(header, True, GOLD_BRIGHT)
    screen.blit(t_surf, t_surf.get_rect(center=(box.centerx, box.y + 44)))

    if phase == "DONE" and winner_idx is not None:
        sub_txt = f"Orden definido. {players[winner_idx].leader} empieza la partida."
    elif phase == "TIEBREAK_PROMPT":
        sub_txt = f"Hay empate en el {active_rank_label}. Pulsa DESEMPATAR para decidir el orden."
    elif current_roll_idx is not None and current_roll_idx < len(players):
        leader_name = players[current_roll_idx].leader
        sub_txt = f"Turno de sorteo: {leader_name}. Lanza el dado."
    else:
        sub_txt = "Orden definido."

    sub_surf = body_font.render(sub_txt, True, TEXT_MAIN)
    screen.blit(sub_surf, sub_surf.get_rect(center=(box.centerx, box.y + 82)))

    count = len(players)
    slot_w = 182
    gap = 18
    total_w = count * slot_w + (count - 1) * gap
    start_x = box.centerx - total_w // 2

    for idx, p in enumerate(players):
        card = pygame.Rect(start_x + idx * (slot_w + gap), box.y + 116, slot_w, 224)
        is_winner = (phase == "DONE" and winner_idx == idx)
        is_turn = (phase == "ROLLING" and idx == current_roll_idx)
        in_tie = (idx in contenders)

        border = GOLD_BRIGHT if is_winner else (p.color if (is_turn or in_tie) else (72, 86, 122))
        bg = (34, 46, 74) if is_winner else PANEL_ALT
        draw_gold_frame(screen, card, bg, border_radius=12, border_w=3 if (is_winner or is_turn) else 2, alpha=235)
        pygame.draw.rect(screen, border, card, width=3 if (is_winner or is_turn) else 2, border_radius=12)

        avatar = load_circular_avatar(p.image_key, 76, border)
        screen.blit(avatar, avatar.get_rect(center=(card.centerx, card.y + 56)))

        name_s = small_font.render(p.leader, True, TEXT_MAIN)
        screen.blit(name_s, name_s.get_rect(center=(card.centerx, card.y + 112)))

        val = rolls[idx]
        if val is not None:
            badge_col = GOLD_BRIGHT if is_winner else TEXT_MAIN
            val_s = title_font.render(str(val), True, badge_col)
            screen.blit(val_s, val_s.get_rect(center=(card.centerx, card.y + 154)))
            pos_num = rank_positions.get(idx) if rank_positions else None
            if phase == "DONE" and pos_num == 1:
                tag = "1° · EMPIEZA"
            elif phase == "DONE" and pos_num:
                tag = f"{pos_num}° TURNO"
            else:
                tag = f"Ronda {tie_round}"
        elif is_turn:
            tag = "LANZANDO..." if is_rolling else "LISTO"
        elif in_tie:
            tag = "DESEMPATE"
        else:
            tag = "ESPERANDO"

        tag_s = small_font.render(tag, True, GOLD if is_winner else TEXT_MUTED)
        screen.blit(tag_s, tag_s.get_rect(center=(card.centerx, card.y + 196)))

    if phase == "ROLLING":
        lbl = "LANZANDO..." if is_rolling else "LANZAR DADO"
        draw_gold_button(
            screen, roll_btn_rect, lbl, subtitle_font,
            roll_btn_rect.collidepoint(mouse_pos) and not is_rolling, primary=not is_rolling
        )
    elif phase == "TIEBREAK_PROMPT":
        draw_gold_button(
            screen, roll_btn_rect, "DESEMPATAR", subtitle_font,
            roll_btn_rect.collidepoint(mouse_pos), primary=True
        )
    else:
        draw_gold_button(
            screen, start_btn_rect, "COMENZAR PARTIDA", subtitle_font,
            start_btn_rect.collidepoint(mouse_pos), primary=True
        )

    draw_gold_button(screen, back_rect, "VOLVER", subtitle_font, back_rect.collidepoint(mouse_pos), primary=False)


def draw_victory_overlay(screen, fonts, winner, restart_rect, mouse_pos):
    title_font, subtitle_font, body_font, _ = fonts
    width, height = screen.get_size()

    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    overlay.fill((8, 10, 18, 220))
    screen.blit(overlay, (0, 0))

    box_rect = pygame.Rect(0, 0, 620, 390)
    box_rect.center = (width // 2, height // 2)
    draw_gold_frame(screen, box_rect, PANEL_DARK, border_radius=16, border_w=3)

    portrait = load_cropped_image(getattr(winner, "image_key", "aurelia"), (96, 96), winner.color)
    p_rect = portrait.get_rect(center=(width // 2, box_rect.y + 72))
    screen.blit(portrait, p_rect)
    pygame.draw.rect(screen, GOLD_BRIGHT, p_rect, width=2)

    crown_surf = title_font.render("¡NÚCLEO INFINITO RECLAMADO!", True, GOLD_BRIGHT)
    screen.blit(crown_surf, crown_surf.get_rect(center=(width // 2, box_rect.y + 148)))

    winner_surf = subtitle_font.render(f"{winner.leader} - {winner.faction_name}", True, winner.color)
    screen.blit(winner_surf, winner_surf.get_rect(center=(width // 2, box_rect.y + 190)))

    attempts = getattr(winner, "total_attempts", 0)
    corrects = getattr(winner, "correct_answers", 0)
    accuracy = int((corrects / attempts) * 100) if attempts > 0 else 100
    stats_surf = body_font.render(
        f"Desempeño: {corrects}/{attempts} aciertos ({accuracy}% de precisión)",
        True,
        (165, 235, 190),
    )
    screen.blit(stats_surf, stats_surf.get_rect(center=(width // 2, box_rect.y + 232)))

    motto_surf = body_font.render(f'"{winner.motto}"', True, TEXT_MUTED)
    screen.blit(motto_surf, motto_surf.get_rect(center=(width // 2, box_rect.y + 268)))

    draw_gold_button(screen, restart_rect, "VOLVER AL MENÚ", subtitle_font, restart_rect.collidepoint(mouse_pos), primary=True)