# Escaleras fijas
LADDERS = {
    4: 14,
    9: 31,
    20: 38,
    28: 54,
    40: 59,
    63: 81,
    71: 91,
}

# Toboganes fijos
SLIDES = {
    17: 7,
    34: 19,
    48: 26,
    62: 43,
    87: 56,
    95: 75,
    98: 79,
}

def resolve_correct_answer_events(player):
    # Revisa si la casilla tiene escalera o tobogan
    events = []

    if player.square in LADDERS:
        old_sq = player.square
        player.square = LADDERS[old_sq]
        events.append(f"¡Portal de Ascenso! Sube de la {old_sq} a la {player.square}.")
    elif player.square in SLIDES:
        old_sq = player.square
        player.square = SLIDES[old_sq]
        events.append(f"¡Fractura de Riemann! Resbala de la {old_sq} a la {player.square}.")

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

def resolve_wrong_answer_events(player):
    # Si el jugador llega a 0 vidas, aparece un tobogán dinámico y restaura las 3 vidas
    events = []

    if player.lives <= 0:
        old_sq = player.square
        player.square = max(1, player.square - 8)
        player.lives = 3
        events.append(
            f"¡Sin vidas! Tobogán de emergencia: retrocede de {old_sq} a {player.square}"
            f"y restaura 3 vidas."
        )

    # Si al caer retrocede a otro tobogán, no baja, permanece en dicha casilla
    return events