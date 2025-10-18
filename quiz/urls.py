from django.urls import path
from .views import (
    QuizView, QuizDetailView, QuestionView, AnswerView,
    SendInvitationView, AcceptInvitationView, ParticipantQuizzesView
)

urlpatterns = [
    # Quiz Creator endpoints
    path('quizzes/', QuizView.as_view(), name='quiz-list'),
    path('quizzes/<uuid:pk>/', QuizDetailView.as_view(), name='quiz-detail'),
    path('quizzes/<uuid:quiz_pk>/questions/', QuestionView.as_view(), name='question-list'),
    path('questions/<uuid:question_pk>/answers/', AnswerView.as_view(), name='answer-list'),
    path('quizzes/<uuid:quiz_pk>/invite/', SendInvitationView.as_view(), name='send-invitation'),

    # Quiz Participant endpoints
    path('invitations/<str:token>/accept/', AcceptInvitationView.as_view(), name='accept-invitation'),
    path('my-quizzes/', ParticipantQuizzesView.as_view(), name='participant-quizzes'),
]
