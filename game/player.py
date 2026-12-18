import pygame
from game.board import get_square_pos

class Player:
    def __init__(self, faction_data, slot_index=0):
        # Representan los datos heredados de la facción seleccionada por el jugador
        self.faction_id = faction_data["id"]
        self.faction_name = faction_data["faction_name"]
        self.leader = faction_data["leader"]
        self.element = faction_data["element"]
        self.motto = faction_data["motto"]
        self.relic = faction_data["relic"]
        self.color = faction_data["color"]
        self.correct_answers = 0
        self.total_attempts = 0

        # Estado de juego principal
        self.square = 1
        self.lives = 3
        self.streak = 0
        self.has_infinite_core = False
        self.slot_index = slot_index # Dos fichas no estarán en el mismo píxel

    def move_steps(self, steps, max_square=100):
        # Calcula la casilla. Si se pasa de 100, el jugador permenece en la casilla actual
        target_square = self.square + steps
        if target_square > max_square:
            return False, self.square

        self.square = target_square
        if self.square == max_square:
            self.has_infinite_core = True
        return True, self.square

    def draw(self, screen, board_x, board_y, cell_size):
        # Se obtiene la casilla superior izquierda de la casilla actual del jugador
        cell_x, cell_y = get_square_pos(self.square, board_x, board_y, cell_size)

        # Desplazamiento según el turno, también permite ver vrias fichas en una casilla
        offsets = [
            (-16, -13),
            (16, -13),
            (-16, 16),
            (16, 16),
        ]
        dx, dy = offsets[self.slot_index % len(offsets)]

        center_x = cell_x + cell_size // 2 + dx
        center_y = cell_y + cell_size // 2 + dy
        radius = 9

        # Ficha circular del líder con un borde oscuro como contraste
        pygame.draw.circle(screen, self.color, (center_x, center_y), radius)
        pygame.draw.circle(screen, (20, 20, 25), (center_x, center_y), radius, 2)