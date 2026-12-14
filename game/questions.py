import json
from pathlib import Path
import random

def load_questions(json_path="data/question_bank.json"):
    # Carga el banco de preguntas y preserva lo símbolos matemáticos y tílder (UTF-8)
    file_path = Path(json_path)
    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    return data

class QuestionManager:
    def __init__(self, questions):
        # Guarda las 80 preguntas y prepara un mazo global
        self.all_questions = list(questions)
        self.deck = []
        self.last_question_id = None
        self._refill_deck()

    def _refill_deck(self):
        # Evita que se repita la misma pregunta
        self.deck = list(self.all_questions)
        random.shuffle(self.deck)

        if (
            self.last_question_id is not None
            and len(self.deck) > 1
            and self.deck[-1]["id"] == self.last_question_id
        ):
            self.deck[-1], self.deck[0] = self.deck[0], self.deck[-1]

    def get_question_for_square(self, square):
        # Extrae una sola pregunta del mazo global
        if not self.all_questions:
            return None

        if not self.deck:
            self._refill_deck()

        question = self.deck.pop()
        self.last_question_id = question["id"]
        return question

def get_hint(question):
    if not question:
        return "No hay pista disponible para esta pregunta."
    return question.get("hint", "Revisa las reglas antes de responder.")

def check_answers(question, selected_index):
    is_correct = selected_index == question["correct_index"]
    return is_correct, question["explanation"]