from django.urls import path

from .views import (
    QuizView, QuizDetailView, QuestionView, QuestionDetailView, AnswerView, AnswerDetailView,
    SendInvitationView, AcceptInvitationView, ParticipantQuizzesView,
    StartQuizView, SubmitAnswerView, CompleteQuizView, SessionResultView,
    QuizProgressView, QuizScoresView, RegisterView, CurrentUserView
)

urlpatterns = [
    # User Authentication endpoints
    path('register/', RegisterView.as_view(), name='register'),
    path('me/', CurrentUserView.as_view(), name='current-user'),

    # Quiz Creator endpoints
    path('quizzes/', QuizView.as_view(), name='quiz-list'),
    path('quizzes/<uuid:pk>/', QuizDetailView.as_view(), name='quiz-detail'),
    path('quizzes/<uuid:quiz_pk>/questions/', QuestionView.as_view(), name='question-list'),
    path('questions/<uuid:question_pk>/', QuestionDetailView.as_view(), name='question-detail'),
    path('quizzes/<uuid:quiz_pk>/questions/<uuid:question_pk>/answers/', AnswerView.as_view(), name='answer-list'),
    path('answers/<uuid:answer_pk>/', AnswerDetailView.as_view(), name='answer-detail'),
    path('quizzes/<uuid:quiz_pk>/invite/', SendInvitationView.as_view(), name='send-invitation'),
    path('quizzes/<uuid:quiz_pk>/progress/', QuizProgressView.as_view(), name='quiz-progress'),
    path('quizzes/<uuid:quiz_pk>/scores/', QuizScoresView.as_view(), name='quiz-scores'),

    # Quiz Participant endpoints
    path('my-quizzes/', ParticipantQuizzesView.as_view(), name='participant-quizzes'),
    path('quizzes/<uuid:quiz_pk>/accept-invitation/', AcceptInvitationView.as_view(), name='accept-invitation'),
    path('quizzes/<uuid:quiz_pk>/start/', StartQuizView.as_view(), name='start-quiz'),
    path('sessions/<uuid:session_pk>/answers/', SubmitAnswerView.as_view(), name='submit-answer'),
    path('sessions/<uuid:session_pk>/complete/', CompleteQuizView.as_view(), name='complete-quiz'),
    path('sessions/<uuid:session_pk>/', SessionResultView.as_view(), name='session-result'),
]
