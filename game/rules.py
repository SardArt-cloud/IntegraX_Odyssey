# Escaleras estáticas
LADDERS = {
    4: 25,
    12: 51,
    28: 46,
    41: 61,
    63: 83,
    74: 88,
}

# Serpiente deslizante
SLIDES = {
    22: 3,
    36: 17,
    56: 37,
    72: 33,
    85: 65,
    98: 40,
}

def resolve_correct_answer_events(player):
    # Revisa si la casilla tiene escalera o tobogan
    events = []

    if player.square in LADDERS:
        old_sq = player.square
        player.square = LADDERS[old_sq]
        events.append(f"¡Portal de Ascenso! Sube de la {old_sq} a la {player.square}.")
    elif player.square in SLIDES:
        events.append(
            f"¡Fractura estabilizada! Respondiste bien y evitas caer por el tobogán en la casilla {player.square}."
        )

    # Escalera dinámica, bono después de 3 aciertos (racha)
    if player.streak >= 3:
        player.streak = 0
        if player.square < 99:
            old_sq = player.square
            player.square = min(99, player.square + 5)
            events.append(
                f"¡Racha de 3 aciertos! Impulso extra de la {old_sq} a la {player.square}."
            )
        else:
            events.append("¡Racha de 3 aciertos! Estás a un paso del Núcleo Infinito")

    return events

def resolve_wrong_answer_events(player, attempted_square, previous_square, die_value):
    # Si el jugador llega a 0 vidas, aparece un tobogán dinámico y restaura las 3 vidas
    events = []

    if attempted_square in SLIDES:
        dest_sq = SLIDES[attempted_square]
        player.square = dest_sq
        events.append(
            f"¡Fractura de Riemann! Al fallar en la {attempted_square} resbalas hasta la casilla {dest_sq}."
        )
    else:
        player.square = previous_square
        events.append(f"Regresas a tu casilla anterior ({previous_square}).")

    if player.lives <= 0:
        old_sq = player.square
        player.square = max(1, player.square - die_value)
        player.lives = 3
        events.append(
            f"¡Sin vidas! Colapso adicional de {old_sq} a {player.square}"
            f"y restaura 3 vidas."
        )

    # Si al caer retrocede a otro tobogán, no baja, permanece en dicha casilla
    return events