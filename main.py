import pygame
from game.board import draw_board
from game.dice import draw_dice, roll_dice
from game.factions import FACTIONS
from game.player import Player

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
info_font = pygame.font.SysFont("arial", 20)
dice_font = pygame.font.SysFont("arial", 36, bold=True)

# Crea una partida de prueba con tres jugadores
selected_factions = FACTIONS[:3]
players = [
    Player(faction_data, slot_index=index)
    for index, faction_data in enumerate(selected_factions)
]

current_turn_index = 0
current_die_value = 1
last_roll_message = "Haz click en el dado para lanzar y moverte."
game_over = False

panel_x = board_x + cell_size * 10 + 25
die_rect = pygame.Rect(panel_x, 220, 90, 90)

def draw_wrapped_text(surface, text, font, color, x, y, max_width, line_height=22):
    words = text.split(" ")
    current_line = ""
    current_y = y

    for word in words:
        test_line = f"{current_line} {word}".strip()
        if font.size(test_line)[0] <= max_width:
            current_line = test_line
        else:
            line_surf = font.render(current_line, True, color)
            surface.blit(line_surf, (x, current_y))
            current_y += line_height
            current_line = word

    if current_line:
        line_surf = font.render(current_line, True, color)
        surface.blit(line_surf, (x, current_y))

def trigger_turn_roll():
    global current_turn_index, current_die_value, last_roll_message, game_over

    current_player = players[current_turn_index]
    current_die_value = roll_dice()
    moved, new_square = current_player.move_steps(current_die_value)

    if not moved:
        last_roll_message = (
            f"{current_player.leader} sacó {current_die_value} "
            f"y se pasa de 100. Permanece en {current_player.square}."
        )
    else:
        last_roll_message = (
            f"{current_player.leader} sacó {current_die_value} "
            f"y avanzó a la casilla {new_square}."
        )

    if current_player.has_infinite_core:
        last_roll_message = (
            f"¡Victoria! {current_player.leader} alcanzó a casilla 100 "
            f"y obtuvo el Núcleo Infinito."
        )
        game_over = True
    else:
        current_turn_index = (current_turn_index + 1) % len(players)

clock = pygame.time.Clock()
running = True

#Ciclo principal
while running:
    mouse_pos = pygame.mouse.get_pos()
    is_die_hovered = die_rect.collidepoint(mouse_pos) and not game_over

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # Verifica que se haya presional el click izquierdo del ratón
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not game_over:
            if die_rect.collidepoint(event.pos):
                trigger_turn_roll()

    # Fondo general
    screen.fill((25, 28, 38))

    # Casillas serpenteantes
    draw_board(screen, board_x, board_y, cell_size, cell_font)
    for player in players:
        player.draw(screen, board_x, board_y, cell_size)

    active_player = players[current_turn_index]
    max_text_width = window_width - panel_x - 20

    turn_surface = info_font.render(
        f"Turno de: {active_player.leader}", True, (240, 240, 245)
    )
    square_surface = info_font.render(
        f"Casilla actual: {active_player.square}", True, (180, 210, 255)
    )

    screen.blit(turn_surface, (panel_x, 70))
    screen.blit(square_surface, (panel_x, 105))
    draw_wrapped_text(
        screen,
        last_roll_message,
        cell_font,
        (220, 220, 170),
        panel_x,
        145,
        max_text_width,
    )

    draw_dice(screen, die_rect, current_die_value, dice_font, is_die_hovered)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()