from game.questions import load_questions
from game.rules import LADDERS, SLIDES

def validate_questions():
    questions = load_questions("data/question_bank.json")
    seen_ids = set()
    errors = []

    required_keys = {"id", "topic", "prompt", "options", "correct_index", "hint", "explanation"}

    for idx, q in enumerate(questions):
        missing = required_keys - set(q.keys())
        if missing:
            errors.append(f"Pregunta en posición {idx} no tiene las llaves: {missing}")
            continue

        qid = q["id"]
        if qid in seen_ids:
            errors.append(f"ID duplicado detectado: {qid}")
        seen_ids.add(qid)

        if not isinstance(q["options"], list) or len(q["options"]) != 3:
            errors.append(f"{qid}: debe tener exactamente 3 opciones.")

        if q["correct_index"] not in (0, 1, 2):
            errors.append("{qid}: correct_index fuera de rango (0, 1, 2).")

    return len(questions), errors

def validate_board_rules():
    errors = []
    overlap = set(LADDERS.keys()) & set(SLIDES.keys())
    if overlap:
        errors.append(f"Casillas con escalera y tobogán al mismo tiempo: {overlap}")

    for start, end in LADDERS.items():
        if not (1 < start < end < 100):
            errors.append(f"Escalera inválida {start} -> {end} (debe subir y no tocar 1 ni 100).")

    for start, end in SLIDES.items():
        if not (1 <= end < start < 100):
            errors.append(f"Tobogán inválido {start} -> {end} (debe bajar y no estar en la 100).")

    return errors

if __name__ == "__main__":
    total_q, q_errors = validate_questions()
    r_errors = validate_board_rules()

    print(f"Preguntas cargadas_ {total_q}")
    print(f"Escaleras activas: {len(LADDERS)} | Toboganes activos: {len(SLIDES)}")

    all_errors = q_errors + r_errors
    if all_errors:
        print("\nSe encontraron detalles por corregir:")
        for err in all_errors:
            print(f" - {err}")
    else:
        print("\n[OK] Banco de preguntas y reglas del tablero validados sin errores.")