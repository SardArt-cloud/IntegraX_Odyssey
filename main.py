import pygame
from game.board import draw_board
from game.dice import draw_dice, roll_dice
from game.factions import FACTIONS
from game.player import Player
from game.questions import QuestionManager, check_answers, get_hint, load_questions

pygame.init()

# Se configura la ventana principal del juego
window_width = 960
window_heigh = 720
screen = pygame.display.set_mode((window_width, window_heigh))
pygame.display.set_caption("IntegraX Odyssey")

#Se configura el tablero de 10x10
board_x = 40
board_y = 60
cell_size = 60
cell_font = pygame.font.SysFont("arial", 15)
info_font = pygame.font.SysFont("arial", 19)
question_font = pygame.font.SysFont("arial", 17)
dice_font = pygame.font.SysFont("arial", 34, bold=True)

# No se repiten las preguntas
selected_factions = FACTIONS[:3]
players = [
    Player(faction_data, slot_index=index)
    for index, faction_data in enumerate(selected_factions)
]

questions_bank = load_questions("data/question_bank.json")
question_manager = QuestionManager(questions_bank)

# Estados del turno: "ROLL_DICE", "ANSWER_QUESTION", "FEEDBACK", "GAME_OVER"
turn_state = "ROLL_DICE"
current_turn_index = 0
current_die_value = 1
previous_square = 1
candidate_square = 1
active_question = None
hint_visible = False
feedback_message = "Haz click en el dado para lanzar."
last_explanation = ""

panel_x = board_x + cell_size * 10 + 25
die_rect = pygame.Rect(panel_x, 195, 80, 80)
hint_button_rect = pygame.Rect(panel_x + 95, 217, 130, 36)
option_rects = [
    pygame.Rect(panel_x, 380, 380, 34),
    pygame.Rect(panel_x, 422, 380, 34),
    pygame.Rect(panel_x, 464, 380, 34),
]

import re


def format_math_text(text):
    # Reemplaza directamente las palabras y operadores por símbolos matemáticos Unicode
    replacements = [
        ("la integral indefinida de", "∫"),
        ("la integral definida", "la ∫ definida"),
        ("la integral de", "∫"),
        ("Integral de", "∫ de"),
        ("integral de", "∫"),
        ("sumatoria desde", "∑ desde"),
        ("sumatoria de", "∑ de"),
        ("Sigma", "Σ"),
        ("Delta x", "Δx"),
        ("raíz de", "√"),
        ("raíz", "√"),
        ("theta", "θ"),
        ("rho", "ρ"),
        ("pi", "π"),
        ("<=", "≤"),
        (">=", "≥"),
        ("->", "→"),
        (" * ", " · "),
        ("*", "·"),
    ]

    formatted = text
    for old, new in replacements:
        formatted = formatted.replace(old, new)

    # Convierte exponentes simples como ^2, ^3, ^n, ^x, ^(-r*t) a superíndices reales (², ³, ⁿ, ˣ...)
    superscript_map = str.maketrans(
        "0123456789+-=()nxyrt",
        "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿˣʸʳᵗ",
    )

    def to_superscript(match):
        exp = match.group(1)
        return exp.translate(superscript_map)

    # Transforma expresiones entre paréntesis ^(2x) o exponentes directos ^2, ^3, ^n
    formatted = re.sub(r"\^\(([0-9+\-=nxyrt]+)\)", to_superscript, formatted)
    formatted = re.sub(r"\^([0-9nxyt]+)", to_superscript, formatted)

    # Subíndices frecuentes de tus talleres (x_i, q_e, p_e, p_d, p_s, Q0, P0)
    sub_replacements = [
        ("x_i", "xᵢ"),
        ("q_e", "qₑ"),
        ("p_e", "pₑ"),
        ("p_d", "pₐ"),
        ("p_s", "pₛ"),
        ("R_ext", "Rₑₓₜ"),
        ("r_int", "rᵢₙₜ"),
        ("f_prom", "fₚᵣₒₘ"),
        ("Q0", "Q₀"),
        ("P0", "P₀"),
        ("q_0", "q₀"),
    ]
    for old, new in sub_replacements:
        formatted = formatted.replace(old, new)

    return formatted


def split_text_lines(text, font, max_width):
    # Formatea primero la notación matemática antes de medir y cortar renglones
    clean_text = format_math_text(text)
    words = clean_text.split(" ")
    lines = []
    current_line = ""
    
    for word in words:
        test_line = f"{current_line} {word}".strip()
        if font.size(test_line)[0] <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    return lines

def draw_wrapped_text(surface, text, font, color, x, y, max_width, line_height=20):
    lines = split_text_lines(text, font, max_width)
    current_y = y

    for line in lines:
        line_surf = font.render(line, True, color)
        surface.blit(line_surf, (x, current_y))
        current_y += line_height

    return current_y

def advance_turn():
    global current_turn_index, turn_state, active_question, hint_visible
    active_question = None
    hint_visible = False
    current_turn_index = (current_turn_index + 1) % len(players)
    turn_state = "ROLL_DICE"

def handle_dice_roll():
    global current_die_value, previous_square, candidate_square
    global active_question, hint_visible, feedback_message, last_explanation, turn_state

    current_player = players[current_turn_index]
    previous_square = current_player.square
    current_die_value = roll_dice()
    target_square = previous_square + current_die_value

    # Si supera la casilla 100, permanecerá en la casilla actual
    if target_square > 100:
        feedback_message = (
            f"{current_player.leader} sacó {current_die_value} y se pasa de 100. "
            f"Permanece en la casilla {current_player.square}."
        )
        last_explanation = "Debes caer exactamente en la casilla 100 para reclamar el Núcleo Infinito."
        turn_state = "FEEDBACK"
        return

    candidate_square = target_square
    current_player.square = candidate_square
    active_question = question_manager.get_question_for_square(candidate_square)
    hint_visible = False
    last_explanation = ""
    feedback_message = (
        f"Dado: {current_die_value} -> Casilla {candidate_square}. "
        f"Responde para confirmar tu avance."
    )
    turn_state = "ANSWER_QUESTION"

def answer_current_question(option_idx):
    global turn_state, last_explanation, feedback_message

    if active_question is None or option_idx >= len(active_question["options"]):
        return

    current_player = players[current_turn_index]
    is_correct, explanation = check_answers(active_question, option_idx)
    last_explanation = explanation

    if is_correct:
        current_player.streak += 1
        current_player.square = candidate_square
        if current_player.square == 100:
            current_player.has_infinite_core = True
            feedback_message = (
                f"¡Victoria! {current_player.leader} llegó exactamente a la casilla 100 "
                f"y obtuvo el Núcleo Infinito."
            )
            turn_state = "GAME_OVER"
            return

        feedback_message = (
            f"¡Correcto! {current_player.leader} asegura la casilla {current_player.square}."
        )
    else:
        current_player.streak = 0
        current_player.lives -= 1
        current_player.square = previous_square
        feedback_message = (
            f"Incorrecto. {current_player.leader} vuelve a la casilla {previous_square} "
            f"y pierde 1 vida (vidas: {current_player.lives})."
        )

    turn_state = "FEEDBACK"

clock = pygame.time.Clock()
running = True

#Ciclo principal
while running:
    mouse_pos = pygame.mouse.get_pos()
    is_die_hovered = die_rect.collidepoint(mouse_pos) and turn_state == "ROLL_DICE"
    is_hint_hovered = (
        hint_button_rect.collidepoint(mouse_pos) and turn_state == "ANSWER_QUESTION"
    )

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # Verifica que se haya presional el click izquierdo del ratón
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if turn_state == "ROLL_DICE" and die_rect.collidepoint(event.pos):
                handle_dice_roll()

            elif turn_state == "ANSWER_QUESTION" and active_question is not None:
                if hint_button_rect.collidepoint(event.pos):
                    hint_visible = True
                else:
                    for idx, rect in enumerate(
                        option_rects[: len(active_question["options"])]
                    ):
                        if rect.collidepoint(event.pos):
                            answer_current_question(idx)
                            break

            elif turn_state == "FEEDBACK":
                advance_turn()

        if event.type == pygame.KEYDOWN and turn_state == "ANSWER_QUESTION":
            if event.key == pygame.K_h:
                hint_visible = True
            elif event.key == pygame.K_1:
                answer_current_question(0)
            elif event.key == pygame.K_2:
                answer_current_question(1)
            elif event.key == pygame.K_3:
                answer_current_question(2)

    # Fondo general
    screen.fill((25, 28, 38))

    # Casillas serpenteantes
    draw_board(screen, board_x, board_y, cell_size, cell_font)
    for player in players:
        player.draw(screen, board_x, board_y, cell_size)

    active_player = players[current_turn_index]
    max_text_width = window_width - panel_x - 20

    screen.blit(
        info_font.render(
            f"Turno: {active_player.leader} | Vidas: {active_player.lives}",
            True,
            (240, 240, 245)
        ),
        (panel_x, 50),
    )

    screen.blit(
        info_font.render(
            f"Casilla: {active_player.square} | Racha: {active_player.streak}",
            True,
            (180, 210, 255),
        ),
        (panel_x, 80),
    )

    msg_end_y = draw_wrapped_text(
        screen,
        feedback_message,
        cell_font,
        (235, 225, 150),
        panel_x,
        112,
        max_text_width,
    )

    # Dado clicable
    draw_dice(screen, die_rect, current_die_value, dice_font, is_die_hovered)

    if turn_state == "ANSWER_QUESTION" and active_question is not None:
        # Botón de Pista
        hint_bg = (90, 75, 35) if is_hint_hovered else (60, 52, 30)
        pygame.draw.rect(screen, hint_bg, hint_button_rect, border_radius=6)
        pygame.draw.rect(
            screen, (225, 185, 75), hint_button_rect, width=1, border_radius=6
        )
        hint_btn_surf = cell_font.render("Ver pista (H)", True, (255, 235, 160))
        screen.blit(hint_btn_surf, hint_btn_surf.get_rect(center=hint_button_rect.center))

        # Tema y Casilla
        q_y = max(msg_end_y + 10, 290)
        square_tag = f"Casilla {candidate_square} - {active_question['topic']}"
        topic_end_y = draw_wrapped_text(
            screen,
            square_tag,
            cell_font,
            (150, 200, 255),
            panel_x,
            q_y,
            max_text_width,
            line_height=19,
        )

        # Enunciado de la pregunta
        q_end_y = draw_wrapped_text(
            screen,
            active_question["prompt"],
            question_font,
            (255, 255, 255),
            panel_x,
            topic_end_y + 4,
            max_text_width,
        )

        # Pista desplegable
        next_y = q_end_y + 6
        if hint_visible:
            next_y = draw_wrapped_text(
                screen,
                get_hint(active_question),
                cell_font,
                (255, 220, 120),
                panel_x,
                next_y,
                max_text_width,
                line_height=19,
            )

        # Botones de opciones autoajustables en altura
        current_opt_y = next_y + 8
        box_width = max_text_width
        for idx, option_text in enumerate(active_question["options"]):
            if idx < len(option_rects):
                opt_lines = split_text_lines(option_text, cell_font, box_width - 20)
                box_height = max(34, len(opt_lines) * 19 + 12)

                option_rects[idx] = pygame.Rect(
                    panel_x, current_opt_y, box_width, box_height
                )
                opt_rect = option_rects[idx]

                hovered = opt_rect.collidepoint(mouse_pos)
                bg = (65, 80, 110) if hovered else (42, 48, 64)
                pygame.draw.rect(screen, bg, opt_rect, border_radius=6)
                pygame.draw.rect(
                    screen, (120, 140, 180), opt_rect, width=1, border_radius=6
                )

                for line_i, line_str in enumerate(opt_lines):
                    opt_surf = cell_font.render(line_str, True, (240, 245, 255))
                    screen.blit(
                        opt_surf, (opt_rect.x + 10, opt_rect.y + 6 + line_i * 19)
                    )

                current_opt_y += box_height + 8

    elif turn_state == "FEEDBACK":
        exp_y = max(msg_end_y + 12, 295)
        exp_end_y = draw_wrapped_text(
            screen,
            f"Explicación: {last_explanation}",
            (180, 240, 200),
            panel_x,
            exp_y,
            max_text_width,
        )
        draw_wrapped_text(
            screen,
            "Haz click en cualquier parte para pasar al siguiente turno.",
            cell_font,
            (200, 200, 215),
            panel_x,
            exp_end_y + 14,
            max_text_width,
        )

    pygame.display.flip()
    clock.tick(60)

pygame.quit()