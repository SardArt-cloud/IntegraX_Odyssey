import random
import pygame

def roll_dice():
    # Lanzamiento del dado de seis caras
    return random.randint(1, 6)

def draw_dice(screen, die_rect, value, font, is_hovered=False):
    # Cambia el tono cuando el cursor está encima
    fill_color = (255, 248, 225) if is_hovered else (238, 232, 215)
    border_color = (220, 150, 40) if is_hovered else (40, 35, 30)

    # Dado y el borde
    pygame.draw.rect(screen, fill_color, die_rect, border_radius=12)
    pygame.draw.rect(screen, border_color, die_rect, width=3, border_radius=12)

    # Número en el dado
    value_surface = font.render(str(value), True, (25, 25, 30))
    value_rect = value_surface.get_rect(center=die_rect.center)
    screen.blit(value_surface, value_rect)