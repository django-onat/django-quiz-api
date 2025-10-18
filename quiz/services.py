from decimal import Decimal


class QuizService:
    @staticmethod
    def calculate_score(session):
        """
        Calculate score for a quiz session.

        Expects session to have total_questions annotated.
        Returns dict with score, correct_answers, total_questions.
        """
        responses = session.responses.select_related('answer').all()

        correct_answers = sum(1 for r in responses if r.answer.is_correct)
        total_questions = session.total_questions

        if total_questions > 0:
            score = (Decimal(correct_answers) / Decimal(total_questions)) * 100
        else:
            score = Decimal(0)

        return {
            'score': round(score, 2),
            'correct_answers': correct_answers,
            'total_questions': total_questions
        }
