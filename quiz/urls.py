from django.urls import path
from .views import QuizView, QuizDetailView, QuestionView, AnswerView

urlpatterns = [
    path('quizzes/', QuizView.as_view(), name='quiz-list'),
    path('quizzes/<uuid:pk>/', QuizDetailView.as_view(), name='quiz-detail'),
    path('quizzes/<uuid:quiz_pk>/questions/', QuestionView.as_view(), name='question-list'),
    path('questions/<uuid:question_pk>/answers/', AnswerView.as_view(), name='answer-list'),
]
