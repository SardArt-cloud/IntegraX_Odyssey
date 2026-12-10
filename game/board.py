import pygame

def get_square_pos(square, board_x, board_y, cell_size):
    # Permite agrupar las filas de 10
    index = square - 1
    row_from_bottom = index // 10
    col_in_row = index % 10

    # Para las filas impartes, recorrido de derecha a izquierda
    if row_from_bottom % 2 == 1:
        col = 9 - col_in_row
    else:
        col = col_in_row

    # Se invierte el índice, de abajo hacia arriba
    row_from_top = 9 - row_from_bottom

    x = board_x + col * cell_size
    y = board_y + row_from_top * cell_size
    return x, y

def draw_board(screen, board_x, board_y, cell_size, font):
    light_cell = (235, 225, 200)
    dark_cell = (195, 175, 140)
    border_color = (60, 45, 30)
    text_color = (25, 20, 15)

    for square in range(1, 101):
        x, y = get_square_pos(square, board_x, board_y, cell_size)
        cell_rect = (x, y, cell_size, cell_size)

        # Se alterna el color de las casillas
        if square % 2 == 0:
            pygame.draw.rect(screen, light_cell, cell_rect)
        else:
            pygame.draw.rect(screen, dark_cell, cell_rect)

        # Grosor de 2 píxeles en el borde de cada casilla
        pygame.draw.rect(screen, border_color, cell_rect, 2)

        # Permite que se muestre el número de la celda en texto
        label = font.render(str(square), True, text_color)
        screen.blit(label, (x + 5, y + 4))