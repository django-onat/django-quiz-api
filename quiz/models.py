import uuid

from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()

"""
Quizzes are represented in a nested way,
Quiz
| - Question 1
| - - - Answer 1 [correct]
| - - - Answer 2
| - Question 2
| - - - Answer 1
| - - - Answer 2 [correct]

"""


class Quiz(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quizzes')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "quizzes"

    def __str__(self):
        return self.title


class Question(models.Model):
    """
    We keep the question order (in order to know in which order to ask the questions. Might be problematic to change the
    order, can be improved by steps (instead of keeping direct order), we currently don't check for conflicts of two
    questions having the same order, however id makes sure to keep the same ordering if two questions have
    the same order.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.text


class Answer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    text = models.TextField()
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class QuizInvitation(models.Model):
    """
    Invitation for the quiz (ideally) sent to participant's email however for now it's just a mapping of email and quiz.
    We don't have an email confirmation system yet so for this assignment any user can claim the email address
    and take the quiz. Only one quiz invitation per email allowed.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='invitations')
    participant_email = models.EmailField()
    accepted_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True,
                                    related_name='accepted_invitations')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['quiz', 'participant_email'], name='unique_invite_per_email')
        ]

    def __str__(self):
        return f"Invitation to take {self.quiz.title} for {self.participant_email}"


class QuizSession(models.Model):
    """
    Model to keep track of the Quiz session that a participant takes, also acts as the submission model.
    Unique constraints limits the participants from taking the same quiz twice.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='sessions')
    participant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quiz_sessions')
    invitation = models.ForeignKey(QuizInvitation, on_delete=models.CASCADE, related_name='sessions')
    score = models.FloatField(null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['quiz', 'participant'], name='unique_quiz_participant')
        ]

    def __str__(self):
        return f"{self.participant.username} - {self.quiz.title}"

    def calculate_score(self):
        """
        Calculate the score out of a hundred.
        """
        responses = self.responses.select_related('answer').all()
        correct_answers = sum(1 for r in responses if r.answer.is_correct)
        total_questions = self.quiz.questions.count()

        if total_questions > 0:
            score = (correct_answers / total_questions) * 100
        else:
            score = 0

        return {
            'score': round(score, 2),
            'correct_answers': correct_answers,
            'total_questions': total_questions
        }


class QuizResponse(models.Model):
    """
    This model holds the responses given by the participant for each question. This enables us to save the questions one
    by one.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(QuizSession, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['session', 'question'], name='unique_session_question')
        ]

    def __str__(self):
        return f"{self.session.participant.username} - Q: {self.question.text[:30]}"
