import pygame
from game.rules import LADDERS, SLIDES

def get_square_pos(square_number, board_x, board_y, cell_size):
    # Permite agrupar las filas de 10
    zero_based = square_number - 1
    row_from_bottom = zero_based // 10
    col_in_row = zero_based % 10

    # Para las filas impartes, recorrido de derecha a izquierda
    if row_from_bottom % 2 == 0:
        col = col_in_row
    else:
        col = 9 - col_in_row


    # Se invierte el índice, de abajo hacia arriba
    row_from_top = 9 - row_from_bottom

    x = board_x + col * cell_size
    y = board_y + row_from_top * cell_size
    return x, y

def get_square_center(square_number, board_x, board_y, cell_size):
    x, y = get_square_pos(square_number, board_x, board_y, cell_size)
    return x + cell_size // 2, y + cell_size // 2

def draw_board(screen, board_x, board_y, cell_size, font):
    light_color = (232, 224, 205)
    dark_color = (198, 184, 155)
    ladder_tile = (195, 230, 195)
    slide_tile = (238, 195, 195)
    core_tile = (245, 215, 110)
    border_color = (45, 42, 38)
    text_color = (35, 35, 40)

    # Proporciona diferentes colores a las escaleras, toboganes y a la casilla de meta
    for square in range(1, 101):
        x, y = get_square_pos(square, board_x, board_y, cell_size)
        row_from_bottom = (square - 1) // 10
        col_in_row = (square - 1) % 10

        if square == 100:
            fill = core_tile
        elif square in LADDERS:
            fill = ladder_tile
        elif square in SLIDES:
            fill = slide_tile
        else:
            is_even = (row_from_bottom + col_in_row) % 2 == 0
            fill = light_color if is_even else dark_color

        rect = pygame.Rect(x, y, cell_size, cell_size)
        pygame.draw.rect(screen, fill, rect)
        pygame.draw.rect(screen, border_color, rect, width=2)

        num_surf = font.render(str(square), True, text_color)
        screen.blit(num_surf, (x + 5, y + 3))

        # Etiqueta en casillas especiales
        if square in LADDERS:
            tag = font.render(f"↑{LADDERS[square]}", True, (25, 110, 45))
            screen.blit(tag, (x + 5, y + cell_size - 21))
        elif square in SLIDES:
            tag = font.render(f"↓{SLIDES[square]}", True, (150, 30, 35))
            screen.blit(tag, (x + 5, y + cell_size - 21))
        elif square == 100:
            tag = font.render("★", True, (140, 95, 10))
            screen.blit(tag, (x + cell_size - 20, y + 3))

    # Visualiza los saltos en el tablero
    for start_sq, end_sq in LADDERS.items():
        start_pos = get_square_center(start_sq, board_x, board_y, cell_size)
        end_pos = get_square_center(end_sq, board_x, board_y, cell_size)
        pygame.draw.line(screen, (200, 60, 60), start_pos, end_pos, 4)
        pygame.draw.circle(screen, (200,  60, 60), end_pos, 5)

    for start_sq, end_sq in SLIDES.items():
        start_pos = get_square_center(start_sq, board_x, board_y, cell_size)
        end_pos = get_square_center(end_sq, board_x, board_y, cell_size)
        pygame.draw.line(screen, (200, 60, 60), start_pos, end_pos, 4)
        pygame.draw.circle(screen, (200, 60, 60), end_pos, 5)