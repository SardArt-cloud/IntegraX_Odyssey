import pygame

def draw_menu_screen(screen, fonts, factions, player_count_buttons, mouse_pos):
    title_font, subtitle_font, body_font, small_font = fonts
    width, height = screen.get_size()

    screen.fill((18, 21, 30))

    # Título y ambientación
    title_surf = title_font.render("INTEGRAX ODYSSEY", True, (245, 215, 110))
    screen.blit(title_surf, title_surf.get_rect(center=(width // 2, 85)))

    sub_surf = subtitle_font.render(
        "La conquista del Núcleo Infinito en el Dominio Integral",
        True,
        (175, 205, 250),
    )
    screen.blit(sub_surf, sub_surf.get_rect(center=(width // 2, 130)))

    lore_lines = [
        "El equilibrio matemático del Dominio Integral se ha fracturado."
        "Avanza por las 100 regiones resolviendo retos de Cálculo Integral,",
        "aprovecha los portales de Ascenso, sobrevive a las Fracturas de Riemann",
        "y llega con tiro exacto a la casilla 100 para reclamar el Núcleo Infinito."
    ]
    for i, line in enumerate(lore_lines):
        line_surf = body_font.render(line, True, (215, 220, 230))
        screen.blit(line_surf, line_surf.get_rect(center=(width // 2, 185 + i * 26)))

    # Tarjetas de las facciones disponibles
    cards_y = 315
    card_w = 220
    card_h = 155
    gap = 20
    total_cards_w = len(factions) * card_w + (len(factions) - 1) * gap
    start_x = (width - total_cards_w) // 2

    for idx, fac in enumerate(factions):
        card_rect = pygame. Rect(start_x + idx * (card_w + gap), cards_y, card_w, card_h)
        pygame.draw.rect(screen, (32, 37, 52), card_rect, border_radius= 10)
        pygame.draw.rect(screen, fac["color"], card_rect, width=2, border_radius=10)

        pygame.draw.circle(screen, fac["color"], (card_rect.x + 22, card_rect.y + 24), 9)
        leader_surf = body_font.render(fac["leader"], True, (245, 245, 250))
        screen.blit(leader_surf, (card_rect.x + 38, card_rect.y + 13))

        fac_surf = small_font.render(fac["faction_name"], True, fac["color"])
        screen.blit(fac_surf, (card_rect.x + 14, card_rect.y + 46))

        elem_surf = small_font.render(f"Elemento: {fac['element']}", True, (190, 200, 215))
        screen.blit(elem_surf, (card_rect.x + 14, card_rect.y + 72))

        relic_surf = small_font.render(f"Reliquia: {fac['relic']}", True, (225, 210, 155))
        screen.blit(relic_surf, (card_rect.x + 14, card_rect.y + 96))

    # Selección de cantidad de jugadores
    prompt_surf = subtitle_font.render(
        "Selecciona cuántos líderes competirán en esta partida:",
        True,
        (240, 240, 245)
    )
    screen.blit(prompt_surf, prompt_surf.get_rect(center=(width // 2, 525)))

    for count, btn_rect in player_count_buttons:
        hovered = btn_rect.collidepoint(mouse_pos)
        bg = (75, 110, 165) if hovered else (45, 62, 95)
        border = (245, 215, 110) if hovered else (130, 160, 210)

        pygame.draw.rect(screen, bg, btn_rect, border_radius=8)
        pygame.draw.rect(screen, border, btn_rect, width=2, border_radius=8)

        label = subtitle_font.render(f"{count} Jugadores", True, (255, 255, 255))
        screen.blit(label, label.get_rect(center=btn_rect.center))

def draw_victory_overlay(screen, fonts, winner, restart_rect, mouse_pos):
    title_font, subtitle_font, body_font, _ = fonts
    width, height = screen.get_size()

    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    overlay.fill((10, 12, 18, 215))
    screen.blit(overlay, (0, 0))

    box_rect = pygame.Rect(0, 0, 580, 340)
    box_rect.center = (width // 2, height // 2)
    pygame.draw.rect(screen, (28, 33, 48), box_rect, border_radius=14)
    pygame.draw.rect(screen, winner.color, box_rect, width=3, border_radius=14)

    crown_surf = title_font.render("¡NÚCLEO INFINITO RECLAMADO!", True, (245, 215, 110))
    screen.blit(crown_surf, crown_surf.get_rect(center=(width // 2, box_rect.y + 55)))

    winner_surf = subtitle_font.render(
        f"Campeón/a: {winner.leader} ({winner.faction_name})",
        True,
        winner.color,
    )
    screen.blit(winner_surf, winner_surf.get_rect(center=(width // 2, box_rect.y + 115)))

    relic_surf = body_font.render(
        f"Canalizó la reliquia '{winner.relic}' hasta la casilla 100.",
        True,
        (225, 230, 240),
    )
    screen.blit(relic_surf, relic_surf.get_rect(center=(width // 2, box_rect.y + 160)))

    motto_surf = body_font.render(f'"{winner.motto}"', True, (190, 215, 245))
    attempts = getattr(winner, "total_attempts", 0)
    corrects = getattr(winner, "correct_answers", 0)
    accuracy = int((corrects / attempts) * 100) if attempts > 0 else 100
    stats_surf = body_font.render(
        f"Dominio de Cálculo: {corrects}/{attempts} ejercicios resueltos ({accuracy}% precisión)",
        True,
        (165, 235, 190),
    )
    screen.blit(stats_surf, stats_surf.get_rect(center=(width // 2, box_rect.y + 230)))
    screen.blit(motto_surf, motto_surf.get_rect(center=(width // 2, box_rect.y + 195)))

    hovered = restart_rect.collidepoint(mouse_pos)
    btn_bg = (60, 130, 85) if hovered else (42, 95, 62)
    pygame.draw.rect(screen, btn_bg, restart_rect, border_radius=8)
    pygame.draw.rect(screen, (180, 240, 200), restart_rect, width=2, border_radius=8)

    btn_text = subtitle_font.render("Volver al menú principal", True, (255, 255, 255))
    screen.blit(btn_text, btn_text.get_rect(center=restart_rect.center))
