import ctypes
import math
import os
import sys
from pathlib import Path
import pygame

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)

if sys.platform == "win32":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("integrax.odyssey.game.v1")
    except Exception:
        pass

from game.assets import (
    draw_faction_emblem,
    has_image_file,
    load_app_icon,
    load_circular_avatar,
    load_cropped_image,
    load_game_logo,
    load_rounded_card_bg,
)
from game.audio import AudioManager
from game.board import draw_board, get_square_center
from game.dice import draw_dice_3d, roll_dice
from game.factions import FACTIONS
from game.math_text import draw_math_lines, layout_math_lines, measure_math_block_height
from game.player import Player
from game.questions import QuestionManager, get_hint, load_questions
from game.rules import (
    LADDERS,
    SLIDES,
    resolve_correct_answer_events,
    resolve_wrong_answer_events,
)
from game.screens import (
    GOLD,
    GOLD_BRIGHT,
    PANEL_DARK,
    TEXT_MAIN,
    TEXT_MUTED,
    draw_faction_select_screen,
    draw_gold_button,
    draw_gold_frame,
    draw_home_screen,
    draw_how_to_play_screen,
    draw_initiative_screen,
    draw_player_count_screen,
    draw_screen_background,
    draw_victory_overlay,
)

try:
    from game.questions import check_answers as verify_question_answer
except ImportError:
    from game.questions import check_answer as verify_question_answer

pygame.init()

window_width = 1140
window_height = 676
screen = pygame.display.set_mode((window_width, window_height))
pygame.display.set_caption("IntegraX Odyssey")
pygame.display.set_icon(load_app_icon(64))

audio = AudioManager()

board_x = 156
board_y = 58
cell_size = 54

panel_x = 720
panel_w = 400

math_font_name = "segoeui"
title_font = pygame.font.SysFont("georgia", 28, bold=True)
brand_font = pygame.font.SysFont("georgia", 18, bold=True)
info_font = pygame.font.SysFont(math_font_name, 18, bold=True)
leader_name_font = pygame.font.SysFont(math_font_name, 16, bold=True)
question_font = pygame.font.SysFont(math_font_name, 16)
cell_font = pygame.font.SysFont(math_font_name, 13, bold=True)
small_font = pygame.font.SysFont(math_font_name, 12)

prompt_math_fonts = (
    pygame.font.SysFont(math_font_name, 20),
    pygame.font.SysFont(math_font_name, 14, bold=True),
    pygame.font.SysFont(math_font_name, 24),
)
option_math_fonts = (
    pygame.font.SysFont(math_font_name, 18),
    pygame.font.SysFont(math_font_name, 13, bold=True),
    pygame.font.SysFont(math_font_name, 21),
)
hint_math_fonts = (
    pygame.font.SysFont(math_font_name, 16),
    pygame.font.SysFont(math_font_name, 12, bold=True),
    pygame.font.SysFont(math_font_name, 19),
)

screen_fonts = (title_font, info_font, question_font, small_font)

questions_bank = load_questions("data/question_bank.json")
question_manager = QuestionManager(questions_bank)

app_state = "HOME"
hints_enabled = True
target_player_count = 2
chosen_faction_indices = []

players = []
winner_player = None
round_number = 1

turn_state = "ROLL_DICE"
current_turn_index = 0
current_die_value = 5
final_die_value = 5
dice_anim_start = 0
dice_anim_duration = 680
last_tick_face_swap = 0

move_anim_start = 0
move_steps_count = 0
move_overshoot = False
die_settle_ms = 260
step_hop_ms = 210
arrival_pause_ms = 320

pending_transitions = []
active_transition = None
event_anim_start = 0
post_feedback_square = None
active_aura_color = None

# Estado del sorteo de iniciativa con desempate obligatorio en cualquier puesto.
initiative_rolls = []
initiative_scores = []
initiative_order_queue = []
initiative_tie_groups = []
initiative_pointer = 0
initiative_tie_round = 1
initiative_winner_idx = None
initiative_phase = "ROLLING"
initiative_active_rank = "1° puesto"
initiative_rank_positions = {}
initiative_anim_start = 0
initiative_anim_duration = 520
initiative_last_swap = 0
initiative_pending_val = 6

previous_square = 1
candidate_square = 1
active_question = None
hint_visible = False
feedback_message = "¡Bienvenido a IntegraX Odyssey! Pulsa LANZAR para iniciar tu conquista."
last_explanation = ""
last_answer_was_correct = True

home_panel_top = window_height - 209
home_buttons = {
    "NEW_GAME": pygame.Rect(window_width // 2 - 190, home_panel_top + 68, 380, 46),
    "HOW_TO_PLAY": pygame.Rect(window_width // 2 - 190, home_panel_top + 126, 182, 40),
    "SETTINGS": pygame.Rect(window_width // 2 + 8, home_panel_top + 126, 182, 40),
}
subscreen_back_rect = pygame.Rect(window_width // 2 - 105, 515, 210, 44)
settings_toggle_rect = pygame.Rect(window_width // 2 - 235, 224, 470, 50)
settings_music_rect = pygame.Rect(window_width // 2 - 235, 290, 470, 50)

max_supported_players = min(4, len(FACTIONS))
possible_counts = [c for c in (2, 3, 4) if c <= max_supported_players]
player_count_buttons = []
c_btn_w, c_btn_h, c_gap = 175, 52, 22
total_c_w = len(possible_counts) * c_btn_w + (len(possible_counts) - 1) * c_gap
c_start_x = (window_width - total_c_w) // 2
for i, cnt in enumerate(possible_counts):
    player_count_buttons.append(
        (cnt, pygame.Rect(c_start_x + i * (c_btn_w + c_gap), 310, c_btn_w, c_btn_h))
    )

faction_card_rects = []
f_card_w, f_card_h, f_gap = 244, 452, 20
total_f_w = len(FACTIONS) * f_card_w + (len(FACTIONS) - 1) * f_gap
f_start_x = (window_width - total_f_w) // 2
for i in range(len(FACTIONS)):
    faction_card_rects.append(
        pygame.Rect(f_start_x + i * (f_card_w + f_gap), 100, f_card_w, f_card_h)
    )
faction_back_rect = pygame.Rect(window_width // 2 - 105, 574, 210, 44)

initiative_roll_btn_rect = pygame.Rect(window_width // 2 - 130, 492, 260, 46)
initiative_start_btn_rect = pygame.Rect(window_width // 2 - 145, 492, 290, 46)
initiative_back_rect = pygame.Rect(window_width // 2 - 105, 588, 210, 40)

music_top_btn_rect = pygame.Rect(window_width - 196, 10, 44, 36)
menu_top_btn_rect = pygame.Rect(window_width - 144, 10, 124, 36)

dice_center_pos = (panel_x + panel_w // 2, 326)
dice_click_rect = pygame.Rect(panel_x + panel_w // 2 - 55, 274, 110, 106)
roll_btn_rect = pygame.Rect(panel_x + 42, 412, panel_w - 84, 42)

modal_hint_rect = pygame.Rect(0, 0, 148, 36)
modal_continue_rect = pygame.Rect(0, 0, 236, 46)
option_rects = [pygame.Rect(0, 0, 10, 10) for _ in range(3)]

restart_button_rect = pygame.Rect(0, 0, 250, 46)
restart_button_rect.center = (window_width // 2, window_height // 2 + 135)


def reset_tokens_visual_state():
    global active_transition, post_feedback_square, active_aura_color
    pending_transitions.clear()
    active_transition = None
    post_feedback_square = None
    active_aura_color = None
    for p in players:
        p.visual_pos = None
        p.hop_height = 0.0


def start_initiative_screen():
    global app_state, players, initiative_rolls, initiative_scores, initiative_order_queue
    global initiative_tie_groups, initiative_pointer, initiative_tie_round
    global initiative_winner_idx, initiative_phase, initiative_active_rank
    global initiative_rank_positions, initiative_anim_start

    players = [
        Player(FACTIONS[f_idx], slot_index=slot_i)
        for slot_i, f_idx in enumerate(chosen_faction_indices)
    ]
    reset_tokens_visual_state()
    n = len(players)
    initiative_rolls = [None] * n
    initiative_scores = [0] * n
    initiative_order_queue = list(range(n))
    initiative_tie_groups = []
    initiative_pointer = 0
    initiative_tie_round = 1
    initiative_winner_idx = None
    initiative_phase = "ROLLING"
    initiative_active_rank = "1° puesto"
    initiative_rank_positions = {}
    initiative_anim_start = 0
    app_state = "INITIATIVE_ROLL"


def trigger_initiative_roll():
    global initiative_anim_start, initiative_last_swap, initiative_pending_val
    if initiative_phase != "ROLLING" or initiative_anim_start != 0:
        return
    if initiative_pointer >= len(initiative_order_queue):
        return
    initiative_pending_val = roll_dice()
    initiative_anim_start = pygame.time.get_ticks()
    initiative_last_swap = initiative_anim_start


def _group_ties(indices, rolls_list):
    buckets = {}
    for idx in indices:
        val = rolls_list[idx] if rolls_list[idx] is not None else -1
        buckets.setdefault(val, []).append(idx)
    return [buckets[k] for k in sorted(buckets.keys(), reverse=True)]


def _finalize_initiative_ranking():
    global initiative_winner_idx, initiative_phase, initiative_rank_positions
    ranked = sorted(
        range(len(players)),
        key=lambda i: (initiative_scores[i], -i),
        reverse=True,
    )
    initiative_winner_idx = ranked[0]
    initiative_rank_positions = {p_idx: pos + 1 for pos, p_idx in enumerate(ranked)}
    initiative_phase = "DONE"


def _prepare_next_tiebreak():
    global initiative_order_queue, initiative_pointer, initiative_tie_round
    global initiative_rolls, initiative_active_rank, initiative_phase

    if not initiative_tie_groups:
        _finalize_initiative_ranking()
        return

    rank_label, group = initiative_tie_groups.pop(0)
    initiative_active_rank = rank_label
    initiative_tie_round += 1
    initiative_order_queue = list(group)
    initiative_pointer = 0
    initiative_rolls = [None] * len(players)
    initiative_phase = "ROLLING"


def _resolve_initiative_round():
    global initiative_tie_groups, initiative_phase

    groups = _group_ties(initiative_order_queue, initiative_rolls)
    weight = 10 ** max(1, (5 - initiative_tie_round))

    for g_pos, group in enumerate(groups):
        bonus = (len(groups) - g_pos) * weight
        for idx in group:
            roll_val = initiative_rolls[idx] if initiative_rolls[idx] is not None else 0
            if initiative_tie_round == 1:
                initiative_scores[idx] = roll_val * 10000 + bonus
            else:
                initiative_scores[idx] += bonus

    pending = []
    running_place = 1
    for group in groups:
        if len(group) > 1:
            pending.append((f"{running_place}° puesto", group))
        running_place += len(group)

    if pending:
        initiative_tie_groups = pending
        initiative_phase = "TIEBREAK_PROMPT"
    elif initiative_tie_groups:
        initiative_phase = "TIEBREAK_PROMPT"
    else:
        _finalize_initiative_ranking()


def update_initiative_animation(now_ms):
    global initiative_anim_start, initiative_last_swap, initiative_pending_val, initiative_pointer

    if initiative_anim_start == 0:
        return

    if now_ms - initiative_last_swap >= 70:
        initiative_pending_val = roll_dice()
        initiative_last_swap = now_ms

    if now_ms - initiative_anim_start >= initiative_anim_duration:
        player_idx = initiative_order_queue[initiative_pointer]
        initiative_rolls[player_idx] = initiative_pending_val
        initiative_pointer += 1
        initiative_anim_start = 0

        if initiative_pointer >= len(initiative_order_queue):
            _resolve_initiative_round()


def commit_initiative_and_start_match():
    global players, current_turn_index, feedback_message

    if initiative_phase != "DONE" or initiative_winner_idx is None:
        return

    ranked_indices = sorted(
        range(len(players)),
        key=lambda i: (initiative_scores[i], -i),
        reverse=True,
    )
    ordered_players = [players[i] for i in ranked_indices]
    for slot_i, p in enumerate(ordered_players):
        p.slot_index = slot_i

    start_match_from_chosen_factions()
    players = ordered_players
    current_turn_index = 0
    orden_txt = " -> ".join(p.leader.split(" ")[0] for p in players)
    feedback_message = f"Orden final: {orden_txt}. ¡Empieza {players[0].leader}!"


def start_match_from_chosen_factions():
    global app_state, players, winner_player, round_number
    global turn_state, current_turn_index, current_die_value
    global active_question, hint_visible, feedback_message, last_explanation

    players = [
        Player(FACTIONS[f_idx], slot_index=slot_i)
        for slot_i, f_idx in enumerate(chosen_faction_indices)
    ]
    reset_tokens_visual_state()
    winner_player = None
    round_number = 1
    current_turn_index = 0
    current_die_value = 5
    active_question = None
    hint_visible = False
    feedback_message = f"¡Bienvenido a IntegraX Odyssey! Turno de {players[0].leader}."
    last_explanation = ""
    turn_state = "ROLL_DICE"
    app_state = "PLAYING"


def split_plain_lines(text, font, max_width):
    words = text.split(" ")
    lines = []
    current_line = ""
    for word in words:
        test = f"{current_line} {word}".strip()
        if font.size(test)[0] <= max_width or not current_line:
            current_line = test
        else:
            lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    return lines


def get_clean_hint_text(question):
    raw = get_hint(question).strip()
    while raw.lower().startswith("pista:"):
        raw = raw[6:].strip()
    return f"Pista: {raw}"


def draw_heart_icon(surface, cx, cy, size, filled=True):
    col = (232, 74, 88) if filled else (62, 68, 88)
    r = size // 3
    pygame.draw.circle(surface, col, (cx - r + 1, cy - r // 2), r)
    pygame.draw.circle(surface, col, (cx + r - 1, cy - r // 2), r)
    pts = [(cx - size // 2 - 1, cy - 1), (cx + size // 2 + 1, cy - 1), (cx, cy + size // 2 + 2)]
    pygame.draw.polygon(surface, col, pts)
    if filled:
        pygame.draw.circle(surface, (255, 165, 175), (cx - r, cy - r // 2 - 1), max(1, r // 3))


def draw_speaker_icon(surface, center, muted=False):
    cx, cy = center
    col = TEXT_MUTED if muted else GOLD_BRIGHT
    cone = [
        (cx - 9, cy - 4),
        (cx - 4, cy - 4),
        (cx + 2, cy - 9),
        (cx + 2, cy + 9),
        (cx - 4, cy + 4),
        (cx - 9, cy + 4),
    ]
    pygame.draw.polygon(surface, col, cone)
    if muted:
        pygame.draw.line(surface, (235, 92, 102), (cx + 5, cy - 5), (cx + 12, cy + 5), 2)
        pygame.draw.line(surface, (235, 92, 102), (cx + 5, cy + 5), (cx + 12, cy - 5), 2)
    else:
        pygame.draw.arc(surface, col, pygame.Rect(cx, cy - 6, 9, 12), -0.8, 0.8, 2)
        pygame.draw.arc(surface, col, pygame.Rect(cx + 2, cy - 9, 13, 18), -0.8, 0.8, 2)


def trigger_dice_animation():
    global turn_state, final_die_value, dice_anim_start, last_tick_face_swap, feedback_message
    final_die_value = roll_dice()
    dice_anim_start = pygame.time.get_ticks()
    last_tick_face_swap = dice_anim_start
    active_player = players[current_turn_index]
    feedback_message = f"{active_player.leader} lanza el dado..."
    turn_state = "DICE_ANIM"


def start_token_movement():
    global current_die_value, previous_square, candidate_square
    global move_anim_start, move_steps_count, move_overshoot, feedback_message, turn_state

    current_die_value = final_die_value
    current_player = players[current_turn_index]
    previous_square = current_player.square
    target_square = previous_square + current_die_value
    move_anim_start = pygame.time.get_ticks()

    if target_square > 100:
        move_overshoot = True
        move_steps_count = 0
        feedback_message = (
            f"¡Salió {current_die_value}! {current_player.leader} supera la casilla 100..."
        )
    else:
        move_overshoot = False
        candidate_square = target_square
        move_steps_count = current_die_value
        feedback_message = (
            f"¡Dado: {current_die_value}! {current_player.leader} avanza hasta la casilla {candidate_square}..."
        )

    turn_state = "MOVE_ANIM"


def update_token_movement(now_ms):
    global active_question, hint_visible, last_explanation, feedback_message
    global turn_state, last_answer_was_correct, post_feedback_square

    current_player = players[current_turn_index]
    elapsed = now_ms - move_anim_start

    if move_overshoot:
        if elapsed >= die_settle_ms + 300:
            pending_transitions.clear()
            post_feedback_square = current_player.square
            last_answer_was_correct = False
            feedback_message = (
                f"{current_player.leader} sacó {current_die_value} y se pasa de 100. "
                f"Se mantiene en la casilla {current_player.square}."
            )
            last_explanation = "Debes caer con tiro exacto en la casilla 100 para reclamar el Núcleo Infinito."
            turn_state = "FEEDBACK"
        return

    if elapsed < die_settle_ms:
        current_player.visual_pos = None
        current_player.hop_height = 0.0
        return

    walk_elapsed = elapsed - die_settle_ms
    total_walk_ms = move_steps_count * step_hop_ms

    if walk_elapsed < total_walk_ms:
        step_idx = int(walk_elapsed // step_hop_ms)
        t = (walk_elapsed % step_hop_ms) / step_hop_ms
        smooth_t = t * t * (3 - 2 * t)

        sq_from = previous_square + step_idx
        sq_to = sq_from + 1
        p_from = current_player.get_board_pixel_pos(sq_from, board_x, board_y, cell_size)
        p_to = current_player.get_board_pixel_pos(sq_to, board_x, board_y, cell_size)

        vx = p_from[0] + (p_to[0] - p_from[0]) * smooth_t
        vy = p_from[1] + (p_to[1] - p_from[1]) * smooth_t
        current_player.visual_pos = (vx, vy)
        current_player.hop_height = math.sin(t * math.pi) * 13.0
        current_player.square = sq_to if t >= 0.5 else sq_from
        return

    current_player.square = candidate_square
    current_player.visual_pos = None
    current_player.hop_height = 0.0

    if walk_elapsed >= total_walk_ms + arrival_pause_ms:
        active_question = question_manager.get_question_for_square(candidate_square)
        hint_visible = False
        last_explanation = ""
        feedback_message = (
            f"Casilla {candidate_square}: responde correctamente para asegurar tu avance."
        )
        turn_state = "ANSWER_QUESTION"


def answer_current_question(option_idx):
    global turn_state, last_explanation, feedback_message, winner_player
    global last_answer_was_correct, post_feedback_square

    if active_question is None or option_idx >= len(active_question["options"]):
        return

    current_player = players[current_turn_index]
    current_player.visual_pos = None
    current_player.hop_height = 0.0
    current_player.total_attempts += 1
    pending_transitions.clear()

    is_correct, explanation = verify_question_answer(active_question, option_idx)
    last_explanation = explanation
    last_answer_was_correct = is_correct

    if is_correct:
        current_player.correct_answers += 1
        current_player.streak += 1
        current_player.square = candidate_square

        if current_player.square == 100:
            current_player.has_infinite_core = True
            winner_player = current_player
            post_feedback_square = 100
            feedback_message = (
                f"¡VICTORIA! {current_player.leader} llegó a la casilla 100 y obtuvo el Núcleo Infinito."
            )
            turn_state = "GAME_OVER"
            return

        base_msg = f"¡Correcto! {current_player.leader} asegura la casilla {candidate_square}."
        extra_events = resolve_correct_answer_events(current_player)
        final_sq = current_player.square

        mid_sq = candidate_square
        if candidate_square in LADDERS:
            mid_sq = LADDERS[candidate_square]
            pending_transitions.append(
                (
                    "LADDER",
                    candidate_square,
                    mid_sq,
                    f"¡Portal de Ascenso! {current_player.leader} sube por la escalera hasta la casilla {mid_sq}.",
                )
            )
        if final_sq > mid_sq:
            pending_transitions.append(
                (
                    "STREAK",
                    mid_sq,
                    final_sq,
                    f"¡Racha de 3 aciertos! {current_player.leader} avanza 5 casillas extra hasta la {final_sq}.",
                )
            )

        post_feedback_square = final_sq
        current_player.square = candidate_square
        feedback_message = base_msg + (" " + " ".join(extra_events) if extra_events else "")
    else:
        current_player.streak = 0
        current_player.lives -= 1
        zero_lives = current_player.lives <= 0

        base_msg = (
            f"Incorrecto. {current_player.leader} pierde 1 vida "
            f"(vidas restantes: {max(0, current_player.lives)})."
        )
        extra_events = resolve_wrong_answer_events(
            current_player, candidate_square, previous_square, current_die_value
        )
        final_sq = current_player.square

        if candidate_square in SLIDES:
            mid_sq = SLIDES[candidate_square]
            pending_transitions.append(
                (
                    "SLIDE",
                    candidate_square,
                    mid_sq,
                    f"¡Serpiente del Vacío! {current_player.leader} resbala hasta la casilla {mid_sq}.",
                )
            )
        else:
            mid_sq = previous_square
            if mid_sq != candidate_square:
                pending_transitions.append(
                    (
                        "RETREAT",
                        candidate_square,
                        mid_sq,
                        f"{current_player.leader} vuelve a su casilla anterior ({mid_sq}).",
                    )
                )

        if zero_lives and final_sq < mid_sq:
            pending_transitions.append(
                (
                    "PENALTY",
                    mid_sq,
                    final_sq,
                    f"¡Sin vidas! {current_player.leader} retrocede {mid_sq - final_sq} casillas hasta la {final_sq} y recupera 3 vidas.",
                )
            )

        post_feedback_square = final_sq
        current_player.square = candidate_square
        feedback_message = base_msg + (" " + " ".join(extra_events) if extra_events else "")

    turn_state = "FEEDBACK"


def start_next_event_transition(now_ms):
    global active_transition, event_anim_start, feedback_message, active_aura_color

    active_transition = pending_transitions.pop(0)
    kind, from_sq, _, msg = active_transition
    event_anim_start = now_ms
    feedback_message = msg

    current_player = players[current_turn_index]
    current_player.square = from_sq
    current_player.visual_pos = None
    current_player.hop_height = 0.0

    aura_map = {
        "LADDER": (250, 214, 98),
        "SLIDE": (188, 95, 245),
        "STREAK": (95, 232, 180),
        "RETREAT": (235, 98, 108),
        "PENALTY": (235, 98, 108),
    }
    active_aura_color = aura_map.get(kind, GOLD_BRIGHT)


def handle_feedback_continue():
    global turn_state, post_feedback_square

    current_player = players[current_turn_index]
    if pending_transitions:
        start_next_event_transition(pygame.time.get_ticks())
        turn_state = "EVENT_ANIM"
    else:
        if post_feedback_square is not None:
            current_player.square = post_feedback_square
            post_feedback_square = None
        advance_turn()


def update_event_animation(now_ms):
    global post_feedback_square

    if active_transition is None:
        advance_turn()
        return

    kind, from_sq, to_sq, _ = active_transition
    current_player = players[current_turn_index]
    elapsed = now_ms - event_anim_start

    if kind == "LADDER":
        travel_ms = 900
        pause_ms = 320
        if elapsed < travel_ms:
            t = elapsed / travel_ms
            st = t * t * (3 - 2 * t)
            c1 = get_square_center(from_sq, board_x, board_y, cell_size)
            c2 = get_square_center(to_sq, board_x, board_y, cell_size)
            p1 = current_player.get_board_pixel_pos(from_sq, board_x, board_y, cell_size)
            slot_dx, slot_dy = p1[0] - c1[0], p1[1] - c1[1]
            center_blend = 1.0 - math.sin(st * math.pi)

            vx = c1[0] + (c2[0] - c1[0]) * st + slot_dx * center_blend
            vy = c1[1] + (c2[1] - c1[1]) * st + slot_dy * center_blend
            current_player.visual_pos = (vx, vy)
            current_player.hop_height = abs(math.sin(st * math.pi * 6.0)) * 4.5
            return

        current_player.square = to_sq
        current_player.visual_pos = None
        current_player.hop_height = 0.0
        done = elapsed >= travel_ms + pause_ms

    elif kind == "SLIDE":
        travel_ms = 980
        pause_ms = 320
        if elapsed < travel_ms:
            t = elapsed / travel_ms
            st = t * t * (3 - 2 * t)
            c1 = get_square_center(from_sq, board_x, board_y, cell_size)
            c2 = get_square_center(to_sq, board_x, board_y, cell_size)
            dx, dy = c2[0] - c1[0], c2[1] - c1[1]
            length = max(1.0, math.hypot(dx, dy))
            nx, ny = -dy / length, dx / length
            wave_amp = min(11.0, length * 0.10)

            envelope = math.sin(st * math.pi)
            offset = math.sin(st * math.pi * 4.0) * wave_amp * envelope

            p1 = current_player.get_board_pixel_pos(from_sq, board_x, board_y, cell_size)
            slot_dx, slot_dy = p1[0] - c1[0], p1[1] - c1[1]
            center_blend = 1.0 - envelope

            vx = c1[0] + dx * st + nx * offset + slot_dx * center_blend
            vy = c1[1] + dy * st + ny * offset + slot_dy * center_blend
            current_player.visual_pos = (vx, vy)
            current_player.hop_height = 0.0
            return

        current_player.square = to_sq
        current_player.visual_pos = None
        current_player.hop_height = 0.0
        done = elapsed >= travel_ms + pause_ms

    else:
        direction = 1 if to_sq >= from_sq else -1
        steps = abs(to_sq - from_sq)
        hop_ms = 145
        pause_ms = 260
        total_walk = max(1, steps) * hop_ms

        if steps > 0 and elapsed < total_walk:
            step_idx = int(elapsed // hop_ms)
            t = (elapsed % hop_ms) / hop_ms
            st = t * t * (3 - 2 * t)
            sq_a = from_sq + direction * step_idx
            sq_b = sq_a + direction

            pa = current_player.get_board_pixel_pos(sq_a, board_x, board_y, cell_size)
            pb = current_player.get_board_pixel_pos(sq_b, board_x, board_y, cell_size)
            vx = pa[0] + (pb[0] - pa[0]) * st
            vy = pa[1] + (pb[1] - pa[1]) * st
            current_player.visual_pos = (vx, vy)
            current_player.hop_height = math.sin(t * math.pi) * 10.5
            current_player.square = sq_b if t >= 0.5 else sq_a
            return

        current_player.square = to_sq
        current_player.visual_pos = None
        current_player.hop_height = 0.0
        done = elapsed >= total_walk + pause_ms

    if done:
        if pending_transitions:
            start_next_event_transition(now_ms)
        else:
            if post_feedback_square is not None:
                current_player.square = post_feedback_square
                post_feedback_square = None
            advance_turn()


def advance_turn():
    global current_turn_index, round_number, turn_state, active_question, hint_visible, feedback_message
    reset_tokens_visual_state()
    active_question = None
    hint_visible = False
    next_idx = (current_turn_index + 1) % len(players)
    if next_idx == 0:
        round_number += 1
    current_turn_index = next_idx
    feedback_message = f"Turno de {players[current_turn_index].leader}. Pulsa LANZAR."
    turn_state = "ROLL_DICE"


def draw_background_ambience():
    draw_screen_background(screen, "bg_castle", veil_alpha=135)

    if not has_image_file("bg_castle"):
        banner_y = 235
        for i, fac in enumerate(FACTIONS):
            bx = 16 + i * 30
            bw, bh = 24, 74
            pts = [
                (bx, banner_y),
                (bx + bw, banner_y),
                (bx + bw, banner_y + bh - 12),
                (bx + bw // 2, banner_y + bh),
                (bx, banner_y + bh - 12),
            ]
            pygame.draw.polygon(screen, (22, 28, 46), pts)
            pygame.draw.polygon(screen, fac["color"], pts, width=2)
            draw_faction_emblem(screen, fac["symbol"], (bx + bw // 2, banner_y + 27), 7, fac["color"])
        pygame.draw.line(screen, GOLD, (12, banner_y), (138, banner_y), 3)


def draw_playing_hud(mouse_pos):
    draw_background_ambience()

    logo_surf = load_game_logo((140, 88))
    if logo_surf is not None:
        screen.blit(logo_surf, logo_surf.get_rect(center=(77, 47)))
    else:
        star_cx, star_cy = 38, 28
        pygame.draw.polygon(
            screen,
            GOLD_BRIGHT,
            [
                (star_cx, star_cy - 17), (star_cx + 4, star_cy - 4), (star_cx + 17, star_cy),
                (star_cx + 4, star_cy + 4), (star_cx, star_cy + 17), (star_cx - 4, star_cy + 4),
                (star_cx - 17, star_cy), (star_cx - 4, star_cy - 4),
            ],
        )
        screen.blit(brand_font.render("INTEGRAX", True, GOLD_BRIGHT), (64, 8))
        screen.blit(brand_font.render("ODYSSEY", True, (228, 212, 168)), (64, 27))

    turn_banner = pygame.Rect(board_x + 160, 10, 220, 36)
    draw_gold_frame(screen, turn_banner, PANEL_DARK, border_radius=10, alpha=225)
    hx, hy = turn_banner.x + 34, turn_banner.centery
    pygame.draw.polygon(
        screen,
        GOLD_BRIGHT,
        [(hx - 6, hy - 9), (hx + 6, hy - 9), (hx, hy), (hx - 6, hy + 9), (hx + 6, hy + 9)],
        width=2,
    )
    t_lbl = info_font.render(f"Ronda {round_number}", True, TEXT_MAIN)
    screen.blit(t_lbl, t_lbl.get_rect(center=(turn_banner.centerx + 14, turn_banner.centery)))

    draw_gold_button(
        screen, music_top_btn_rect, "", cell_font,
        music_top_btn_rect.collidepoint(mouse_pos), primary=False
    )
    draw_speaker_icon(screen, music_top_btn_rect.center, muted=(audio.muted or audio.volume == 0.0))

    draw_gold_button(
        screen, menu_top_btn_rect, "MENÚ (ESC)", cell_font,
        menu_top_btn_rect.collidepoint(mouse_pos), primary=False
    )

    draw_board(screen, board_x, board_y, cell_size, cell_font)
    for idx, player in enumerate(players):
        if idx != current_turn_index:
            player.draw(screen, board_x, board_y, cell_size, is_active=False)

    active_player = players[current_turn_index]
    if turn_state == "EVENT_ANIM" and active_aura_color is not None:
        if active_player.visual_pos is not None:
            ax, ay = int(active_player.visual_pos[0]), int(active_player.visual_pos[1] - active_player.hop_height)
        else:
            ax, ay = active_player.get_board_pixel_pos(active_player.square, board_x, board_y, cell_size)
        aura_surf = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.circle(aura_surf, (*active_aura_color, 95), (24, 24), 20)
        pygame.draw.circle(aura_surf, (*active_aura_color, 185), (24, 24), 14, width=2)
        screen.blit(aura_surf, (ax - 24, ay - 24))

    active_player.draw(screen, board_x, board_y, cell_size, is_active=True)

    leader_card = pygame.Rect(panel_x, 50, panel_w, 214)
    draw_gold_frame(screen, leader_card, PANEL_DARK, border_radius=12, alpha=225)

    p_size = 148
    p_pos = (leader_card.x + 12, leader_card.y + 8)
    portrait = load_cropped_image(active_player.image_key, (p_size, p_size), active_player.color)
    screen.blit(portrait, p_pos)
    pygame.draw.rect(screen, GOLD, pygame.Rect(p_pos[0], p_pos[1], p_size, p_size), width=2)

    pos_s = small_font.render(f"Casilla {active_player.square}/100", True, GOLD_BRIGHT)
    screen.blit(pos_s, pos_s.get_rect(center=(p_pos[0] + p_size // 2, leader_card.y + 166)))

    emblem_cx = leader_card.x + 284
    draw_faction_emblem(
        screen,
        active_player.symbol,
        (emblem_cx, leader_card.y + 92),
        80,
        active_player.color,
        max_size=(228, 166),
    )

    pygame.draw.line(
        screen, (65, 78, 112),
        (leader_card.x + 14, leader_card.y + 178),
        (leader_card.right - 14, leader_card.y + 178), 1
    )

    status_cy = leader_card.y + 196
    for h_i in range(3):
        draw_heart_icon(
            screen, leader_card.x + 28 + h_i * 23, status_cy, 15,
            filled=(h_i < active_player.lives)
        )

    name_s = leader_name_font.render(active_player.leader, True, TEXT_MAIN)
    name_rect = name_s.get_rect(center=(leader_card.centerx + 12, status_cy))
    max_name_w = (leader_card.right - 112) - (leader_card.x + 104)
    if name_rect.width > max_name_w:
        name_s = cell_font.render(active_player.leader, True, TEXT_MAIN)
        name_rect = name_s.get_rect(center=(leader_card.centerx + 12, status_cy))
    screen.blit(name_s, name_rect)

    streak_s = cell_font.render(f"Racha: {active_player.streak}/3", True, TEXT_MAIN)
    screen.blit(streak_s, streak_s.get_rect(midright=(leader_card.right - 16, status_cy)))

    dice_card = pygame.Rect(panel_x, 270, panel_w, 196)
    draw_gold_frame(screen, dice_card, PANEL_DARK, border_radius=12, alpha=225)

    is_rolling = turn_state == "DICE_ANIM"
    anim_prog = 0.0
    if is_rolling:
        anim_prog = min(1.0, (pygame.time.get_ticks() - dice_anim_start) / dice_anim_duration)

    can_roll = turn_state == "ROLL_DICE"
    dice_hovered = can_roll and (dice_click_rect.collidepoint(mouse_pos) or roll_btn_rect.collidepoint(mouse_pos))
    draw_dice_3d(
        screen, dice_center_pos, current_die_value,
        is_rolling=is_rolling, anim_progress=anim_prog, is_hovered=dice_hovered
    )

    val_lbl = cell_font.render(f"Dados: {current_die_value}", True, TEXT_MUTED)
    screen.blit(val_lbl, val_lbl.get_rect(center=(panel_x + panel_w // 2, 395)))

    if is_rolling:
        btn_label = "LANZANDO..."
    elif turn_state in ("MOVE_ANIM", "EVENT_ANIM"):
        btn_label = "EN MOVIMIENTO..."
    else:
        btn_label = "LANZAR"

    draw_gold_button(
        screen, roll_btn_rect, btn_label, info_font,
        roll_btn_rect.collidepoint(mouse_pos) and can_roll,
        primary=can_roll,
    )

    roster_card = pygame.Rect(panel_x, 474, panel_w, 134)
    draw_gold_frame(screen, roster_card, PANEL_DARK, border_radius=12, alpha=225)
    r_title = cell_font.render("Jugadores", True, GOLD_BRIGHT)
    screen.blit(r_title, r_title.get_rect(center=(roster_card.centerx, roster_card.y + 16)))

    slot_w = panel_w // len(players)
    for idx, p in enumerate(players):
        cx = roster_card.x + slot_w * idx + slot_w // 2
        cy = roster_card.y + 56
        ring_col = GOLD_BRIGHT if idx == current_turn_index else p.color
        avatar = load_circular_avatar(p.image_key, 44, ring_col)
        screen.blit(avatar, (cx - 22, cy - 22))
        if idx == current_turn_index:
            pygame.draw.circle(screen, GOLD_BRIGHT, (cx, cy), 24, width=2)

        short_n = p.leader.split(" ")[0]
        n_surf = small_font.render(f"{short_n} ({p.square})", True, TEXT_MAIN)
        screen.blit(n_surf, n_surf.get_rect(center=(cx, cy + 32)))

        for h_i in range(3):
            draw_heart_icon(screen, cx - 13 + h_i * 13, cy + 49, 8, filled=(h_i < p.lives))

    scroll_bar = pygame.Rect(28, 618, window_width - 56, 46)
    draw_gold_frame(screen, scroll_bar, (16, 21, 36), border_radius=10, alpha=230)
    sx, sy = scroll_bar.x + 24, scroll_bar.centery
    pygame.draw.rect(screen, GOLD, pygame.Rect(sx - 9, sy - 10, 18, 20), border_radius=4)
    pygame.draw.line(screen, (60, 42, 12), (sx - 4, sy - 4), (sx + 4, sy - 4), 2)
    pygame.draw.line(screen, (60, 42, 12), (sx - 4, sy + 2), (sx + 4, sy + 2), 2)

    bar_lines = layout_math_lines(
        feedback_message, hint_math_fonts, scroll_bar.width - 70, allow_fractions=False
    )
    if bar_lines:
        y_off = scroll_bar.y + (12 if len(bar_lines) == 1 else 3)
        draw_math_lines(screen, bar_lines[:2], hint_math_fonts, TEXT_MAIN, scroll_bar.x + 50, y_off, line_height=20)


def _draw_modal_container(modal_rect):
    if has_image_file("bg_questions"):
        bg_surf = load_rounded_card_bg("bg_questions", modal_rect.size, border_radius=16, veil_alpha=178)
        screen.blit(bg_surf, modal_rect.topleft)
        pygame.draw.rect(screen, GOLD, modal_rect, width=3, border_radius=16)
    else:
        draw_gold_frame(screen, modal_rect, PANEL_DARK, border_radius=16, border_w=3)


def _draw_glass_box(rect, fill_rgba=(12, 17, 32, 172), border_color=(62, 78, 114), radius=9, border_w=1):
    glass = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(glass, fill_rgba, glass.get_rect(), border_radius=radius)
    screen.blit(glass, rect.topleft)
    if border_w > 0:
        pygame.draw.rect(screen, border_color, rect, width=border_w, border_radius=radius)


def draw_question_or_feedback_modal(mouse_pos):
    overlay = pygame.Surface((window_width, window_height), pygame.SRCALPHA)
    overlay.fill((6, 9, 16, 196))
    screen.blit(overlay, (0, 0))

    modal_w = 780
    pad_side = 34
    content_w = modal_w - pad_side * 2

    if turn_state == "ANSWER_QUESTION" and active_question is not None:
        header_text = f"Casilla {candidate_square}  ·  {active_question['topic']}"
        header_max_w = content_w - (168 if hints_enabled else 0)
        header_lines = split_plain_lines(header_text, info_font, header_max_w)
        header_block_h = max(36, len(header_lines) * 24)

        prompt_lines = layout_math_lines(active_question["prompt"], prompt_math_fonts, content_w - 20)
        prompt_h = measure_math_block_height(prompt_lines, prompt_math_fonts, line_height=31)

        hint_lines = []
        hint_box_h = 0
        if hint_visible and hints_enabled:
            clean_hint = get_clean_hint_text(active_question)
            hint_lines = layout_math_lines(clean_hint, hint_math_fonts, content_w - 28)
            hint_content_h = measure_math_block_height(
                hint_lines, hint_math_fonts, line_height=23, trim_last_gap=True
            )
            hint_box_h = hint_content_h + 16

        opt_layouts = []
        opts_total_h = 0
        for opt_text in active_question["options"]:
            o_lines = layout_math_lines(opt_text, option_math_fonts, content_w - 36)
            o_content_h = measure_math_block_height(
                o_lines, option_math_fonts, line_height=27, trim_last_gap=True
            )
            box_h = max(46, o_content_h + 16)
            opt_layouts.append((o_lines, o_content_h, box_h))
            opts_total_h += box_h

        opt_gap = 11
        pad_top = 20
        div_gap = 16
        opts_top_gap = 18

        raw_h = (
            pad_top + header_block_h + 10 + div_gap + prompt_h
            + (12 + hint_box_h if hint_box_h else 0)
            + opts_top_gap + opts_total_h + opt_gap * max(0, len(opt_layouts) - 1) + 22
        )

        if raw_h > window_height - 24:
            opt_gap = 7
            div_gap = 12
            opts_top_gap = 12
            pad_top = 15
            raw_h = (
                pad_top + header_block_h + 8 + div_gap + prompt_h
                + (10 + hint_box_h if hint_box_h else 0)
                + opts_top_gap + opts_total_h + opt_gap * max(0, len(opt_layouts) - 1) + 16
            )

        modal_h = max(400, min(window_height - 16, raw_h))
        modal_rect = pygame.Rect(0, 0, modal_w, modal_h)
        modal_rect.center = (window_width // 2, window_height // 2)
        _draw_modal_container(modal_rect)

        pad_x = modal_rect.x + pad_side
        cur_y = modal_rect.y + pad_top

        for idx_l, h_line in enumerate(header_lines):
            screen.blit(info_font.render(h_line, True, GOLD_BRIGHT), (pad_x, cur_y + idx_l * 24))

        if hints_enabled:
            modal_hint_rect.topleft = (
                modal_rect.right - pad_side - modal_hint_rect.width,
                modal_rect.y + pad_top - 2,
            )
            draw_gold_button(
                screen, modal_hint_rect, "Ver pista (H)", cell_font,
                modal_hint_rect.collidepoint(mouse_pos), primary=False
            )

        divider_y = cur_y + header_block_h + 10
        pygame.draw.line(
            screen, (72, 90, 128),
            (pad_x, divider_y), (modal_rect.right - pad_side, divider_y), 1
        )

        cur_y = divider_y + div_gap
        prompt_glass = pygame.Rect(pad_x, cur_y - 6, content_w, prompt_h + 8)
        _draw_glass_box(prompt_glass, fill_rgba=(11, 16, 30, 168), border_color=(56, 72, 108), radius=9)
        cur_y = draw_math_lines(
            screen, prompt_lines, prompt_math_fonts, TEXT_MAIN,
            pad_x + 10, cur_y, line_height=31
        )

        if hint_lines:
            cur_y += 10
            h_rect = pygame.Rect(pad_x, cur_y, content_w, hint_box_h)
            _draw_glass_box(h_rect, fill_rgba=(28, 28, 20, 210), border_color=(198, 162, 72), radius=8)
            draw_math_lines(
                screen, hint_lines, hint_math_fonts, (252, 222, 130),
                pad_x + 14, cur_y + 8, line_height=23
            )
            cur_y += hint_box_h

        opt_y = cur_y + opts_top_gap
        for idx, (o_lines, o_content_h, box_h) in enumerate(opt_layouts):
            if idx < len(option_rects):
                rect = pygame.Rect(pad_x, opt_y, content_w, box_h)
                option_rects[idx] = rect

                hovered = rect.collidepoint(mouse_pos)
                bg_rgba = (38, 54, 88, 228) if hovered else (18, 25, 44, 208)
                border = GOLD_BRIGHT if hovered else (86, 104, 146)
                _draw_glass_box(rect, fill_rgba=bg_rgba, border_color=border, radius=9, border_w=2)

                text_y = rect.y + (box_h - o_content_h) // 2
                draw_math_lines(
                    screen, o_lines, option_math_fonts, TEXT_MAIN,
                    rect.x + 18, text_y, line_height=27
                )
                opt_y += box_h + opt_gap

    elif turn_state == "FEEDBACK":
        ev_lines = layout_math_lines(feedback_message, option_math_fonts, content_w - 24)
        exp_lines = layout_math_lines(f"Explicación: {last_explanation}", option_math_fonts, content_w - 24)

        ev_h = measure_math_block_height(ev_lines, option_math_fonts, line_height=28)
        exp_h = measure_math_block_height(exp_lines, option_math_fonts, line_height=28)

        calculated_h = 92 + ev_h + 14 + exp_h + 90
        modal_h = max(340, min(window_height - 20, calculated_h))
        modal_rect = pygame.Rect(0, 0, modal_w, modal_h)
        modal_rect.center = (window_width // 2, window_height // 2)
        _draw_modal_container(modal_rect)

        pad_x = modal_rect.x + pad_side
        badge_col = (88, 214, 141) if last_answer_was_correct else (235, 105, 110)
        title_txt = "¡RESPUESTA CORRECTA!" if last_answer_was_correct else "RETROALIMENTACIÓN DEL TURNO"
        t_surf = title_font.render(title_txt, True, badge_col)
        screen.blit(t_surf, t_surf.get_rect(center=(modal_rect.centerx, modal_rect.y + 40)))

        body_glass = pygame.Rect(pad_x, modal_rect.y + 74, content_w, ev_h + exp_h + 28)
        _draw_glass_box(body_glass, fill_rgba=(11, 16, 30, 178), border_color=(62, 78, 114), radius=10)

        ev_end_y = draw_math_lines(
            screen, ev_lines, option_math_fonts, GOLD_BRIGHT,
            pad_x + 12, modal_rect.y + 84, line_height=28
        )
        draw_math_lines(
            screen, exp_lines, option_math_fonts, TEXT_MAIN,
            pad_x + 12, ev_end_y + 12, line_height=28
        )

        modal_continue_rect.center = (modal_rect.centerx, modal_rect.bottom - 40)
        draw_gold_button(
            screen, modal_continue_rect, "CONTINUAR", info_font,
            modal_continue_rect.collidepoint(mouse_pos), primary=True
        )


clock = pygame.time.Clock()
running = True

while running:
    mouse_pos = pygame.mouse.get_pos()
    now_ms = pygame.time.get_ticks()
    audio.sync_state(app_state)

    if app_state == "INITIATIVE_ROLL":
        update_initiative_animation(now_ms)
    elif app_state == "PLAYING" and turn_state == "DICE_ANIM":
        if now_ms - last_tick_face_swap >= 75:
            current_die_value = roll_dice()
            last_tick_face_swap = now_ms
        if now_ms - dice_anim_start >= dice_anim_duration:
            start_token_movement()
    elif app_state == "PLAYING" and turn_state == "MOVE_ANIM":
        update_token_movement(now_ms)
    elif app_state == "PLAYING" and turn_state == "EVENT_ANIM":
        update_event_animation(now_ms)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_m:
                audio.toggle_mute()
            elif event.key == pygame.K_ESCAPE and app_state != "HOME":
                initiative_anim_start = 0
                reset_tokens_visual_state()
                app_state = "HOME"
            elif app_state == "INITIATIVE_ROLL":
                if event.key == pygame.K_SPACE:
                    if initiative_phase == "ROLLING":
                        trigger_initiative_roll()
                    elif initiative_phase == "TIEBREAK_PROMPT":
                        _prepare_next_tiebreak()
                elif event.key == pygame.K_RETURN and initiative_phase == "DONE":
                    commit_initiative_and_start_match()
            elif app_state == "PLAYING" and turn_state == "ROLL_DICE" and event.key == pygame.K_SPACE:
                trigger_dice_animation()
            elif app_state == "PLAYING" and turn_state == "ANSWER_QUESTION":
                if event.key == pygame.K_h and hints_enabled:
                    hint_visible = True
                elif event.key == pygame.K_1:
                    answer_current_question(0)
                elif event.key == pygame.K_2:
                    answer_current_question(1)
                elif event.key == pygame.K_3:
                    answer_current_question(2)
            elif app_state == "PLAYING" and turn_state == "FEEDBACK" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                handle_feedback_continue()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if app_state == "HOME":
                if home_buttons["NEW_GAME"].collidepoint(event.pos):
                    app_state = "SELECT_COUNT"
                elif home_buttons["HOW_TO_PLAY"].collidepoint(event.pos):
                    app_state = "HOW_TO_PLAY"
                elif home_buttons["SETTINGS"].collidepoint(event.pos):
                    app_state = "SETTINGS"

            elif app_state == "HOW_TO_PLAY":
                if subscreen_back_rect.collidepoint(event.pos):
                    app_state = "HOME"

            elif app_state == "SETTINGS":
                if settings_toggle_rect.collidepoint(event.pos):
                    hints_enabled = not hints_enabled
                elif settings_music_rect.collidepoint(event.pos):
                    audio.cycle_volume()
                elif subscreen_back_rect.collidepoint(event.pos):
                    app_state = "HOME"

            elif app_state == "SELECT_COUNT":
                if subscreen_back_rect.collidepoint(event.pos):
                    app_state = "HOME"
                else:
                    for count, rect in player_count_buttons:
                        if rect.collidepoint(event.pos):
                            target_player_count = count
                            chosen_faction_indices = []
                            app_state = "SELECT_FACTIONS"
                            break

            elif app_state == "SELECT_FACTIONS":
                if faction_back_rect.collidepoint(event.pos):
                    if chosen_faction_indices:
                        chosen_faction_indices.pop()
                    else:
                        app_state = "SELECT_COUNT"
                else:
                    for f_idx, rect in enumerate(faction_card_rects):
                        if rect.collidepoint(event.pos) and f_idx not in chosen_faction_indices:
                            chosen_faction_indices.append(f_idx)
                            if len(chosen_faction_indices) == target_player_count:
                                start_initiative_screen()
                            break

            elif app_state == "INITIATIVE_ROLL":
                if initiative_back_rect.collidepoint(event.pos):
                    initiative_anim_start = 0
                    chosen_faction_indices = []
                    app_state = "SELECT_FACTIONS"
                elif initiative_phase == "ROLLING" and initiative_roll_btn_rect.collidepoint(event.pos):
                    trigger_initiative_roll()
                elif initiative_phase == "TIEBREAK_PROMPT" and initiative_roll_btn_rect.collidepoint(event.pos):
                    _prepare_next_tiebreak()
                elif initiative_phase == "DONE" and initiative_start_btn_rect.collidepoint(event.pos):
                    commit_initiative_and_start_match()

            elif app_state == "PLAYING":
                if music_top_btn_rect.collidepoint(event.pos):
                    audio.toggle_mute()
                elif menu_top_btn_rect.collidepoint(event.pos):
                    reset_tokens_visual_state()
                    app_state = "HOME"
                elif turn_state == "ROLL_DICE":
                    if roll_btn_rect.collidepoint(event.pos) or dice_click_rect.collidepoint(event.pos):
                        trigger_dice_animation()
                elif turn_state == "ANSWER_QUESTION" and active_question is not None:
                    if hints_enabled and modal_hint_rect.collidepoint(event.pos):
                        hint_visible = True
                    else:
                        for idx, rect in enumerate(option_rects[: len(active_question["options"])]):
                            if rect.collidepoint(event.pos):
                                answer_current_question(idx)
                                break
                elif turn_state == "FEEDBACK":
                    if modal_continue_rect.collidepoint(event.pos):
                        handle_feedback_continue()
                elif turn_state == "GAME_OVER":
                    if restart_button_rect.collidepoint(event.pos):
                        app_state = "HOME"

    if app_state == "HOME":
        draw_home_screen(screen, screen_fonts, home_buttons, mouse_pos)
    elif app_state == "HOW_TO_PLAY":
        draw_how_to_play_screen(screen, screen_fonts, subscreen_back_rect, mouse_pos, is_settings=False)
    elif app_state == "SETTINGS":
        draw_how_to_play_screen(
            screen,
            screen_fonts,
            subscreen_back_rect,
            mouse_pos,
            hints_enabled=hints_enabled,
            toggle_rect=settings_toggle_rect,
            is_settings=True,
            music_label=audio.status_label(),
            music_rect=settings_music_rect,
            music_active=(not audio.muted and audio.volume > 0.0),
        )
    elif app_state == "SELECT_COUNT":
        draw_player_count_screen(screen, screen_fonts, player_count_buttons, subscreen_back_rect, mouse_pos)
    elif app_state == "SELECT_FACTIONS":
        draw_faction_select_screen(
            screen, screen_fonts, FACTIONS, faction_card_rects,
            chosen_faction_indices, target_player_count, faction_back_rect, mouse_pos
        )
    elif app_state == "INITIATIVE_ROLL":
        is_init_rolling = initiative_anim_start != 0
        current_roller_idx = (
            initiative_order_queue[initiative_pointer]
            if (initiative_phase == "ROLLING" and initiative_pointer < len(initiative_order_queue))
            else None
        )
        display_rolls = list(initiative_rolls)
        if is_init_rolling and current_roller_idx is not None:
            display_rolls[current_roller_idx] = initiative_pending_val

        contenders = set(initiative_order_queue) if initiative_phase == "TIEBREAK_PROMPT" else set()
        draw_initiative_screen(
            screen,
            screen_fonts,
            players,
            display_rolls,
            current_roller_idx,
            contenders,
            initiative_tie_round,
            initiative_winner_idx,
            initiative_phase,
            initiative_active_rank,
            initiative_rank_positions,
            is_init_rolling,
            initiative_roll_btn_rect,
            initiative_start_btn_rect,
            initiative_back_rect,
            mouse_pos,
        )
    elif app_state == "PLAYING":
        draw_playing_hud(mouse_pos)
        if turn_state in ("ANSWER_QUESTION", "FEEDBACK"):
            draw_question_or_feedback_modal(mouse_pos)
        elif turn_state == "GAME_OVER" and winner_player is not None:
            draw_victory_overlay(screen, screen_fonts, winner_player, restart_button_rect, mouse_pos)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()