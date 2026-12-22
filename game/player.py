import pygame
from game.board import get_square_pos


class Player:
    def __init__(self, faction_data, slot_index):
        self.id = faction_data["id"]
        self.faction_name = faction_data["faction_name"]
        self.leader = faction_data["leader"]
        self.color = faction_data["color"]
        self.element = faction_data["element"]
        self.relic = faction_data["relic"]
        self.motto = faction_data["motto"]
        self.image_key = faction_data.get("image_key", "aurelia")
        self.symbol = faction_data.get("symbol", "cosmos")

        self.slot_index = slot_index
        self.square = 1
        self.lives = 3
        self.streak = 0
        self.has_infinite_core = False
        self.correct_answers = 0
        self.total_attempts = 0

        # Posición temporal interpolada durante la animación de avance
        self.visual_pos = None
        self.hop_height = 0.0

    def get_board_pixel_pos(self, square_number, board_x, board_y, cell_size):
        tile_x, tile_y = get_square_pos(square_number, board_x, board_y, cell_size)
        offsets = [
            (0.28, 0.70),
            (0.72, 0.70),
            (0.28, 0.34),
            (0.72, 0.34),
        ]
        ox, oy = offsets[self.slot_index % 4]
        return int(tile_x + cell_size * ox), int(tile_y + cell_size * oy)

    def draw(self, screen, board_x, board_y, cell_size, is_active=False):
        if self.visual_pos is not None:
            base_cx, base_cy = int(self.visual_pos[0]), int(self.visual_pos[1])
        else:
            base_cx, base_cy = self.get_board_pixel_pos(
                self.square, board_x, board_y, cell_size
            )

        hop = int(self.hop_height)
        cx = base_cx
        cy = base_cy - hop
        radius = max(9, cell_size // 6)

        # Sombra sobre la casilla mientras la ficha salta en el aire
        shadow_r = max(6, radius + 2 - hop // 4)
        pygame.draw.circle(screen, (8, 10, 18), (base_cx + 1, base_cy + 2), shadow_r)
        if is_active:
            pygame.draw.circle(screen, (250, 218, 115), (cx, cy), radius + 3)

        pygame.draw.circle(screen, self.color, (cx, cy), radius)
        pygame.draw.circle(screen, (245, 232, 185), (cx, cy), radius, width=2)
        pygame.draw.circle(screen, (255, 255, 255), (cx - 3, cy - 3), 2)