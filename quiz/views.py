from django.http import Http404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import Quiz, Question, Answer
from .serializers import QuizSerializer, QuestionSerializer, AnswerSerializer


class QuizView(generics.ListCreateAPIView):
    serializer_class = QuizSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Quiz.objects.filter(creator=self.request.user).prefetch_related('questions__answers')

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user)


class QuizDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = QuizSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Quiz.objects.filter(creator=self.request.user).prefetch_related('questions__answers')


class QuestionView(generics.ListCreateAPIView):
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        quiz_id = self.kwargs['quiz_pk']
        return Question.objects.filter(quiz_id=quiz_id, quiz__creator=self.request.user).prefetch_related('answers')

    def perform_create(self, serializer):
        quiz_id = self.kwargs['quiz_pk']
        try:
            quiz = Quiz.objects.get(id=quiz_id, creator=self.request.user)
        except Quiz.DoesNotExist:
            raise Http404
        serializer.save(quiz=quiz)


class AnswerView(generics.ListCreateAPIView):
    serializer_class = AnswerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        question_id = self.kwargs['question_pk']
        return Answer.objects.filter(question_id=question_id, question__quiz__creator=self.request.user)

    def perform_create(self, serializer):
        question_id = self.kwargs['question_pk']
        try:
            question = Question.objects.select_related('quiz').get(id=question_id, quiz__creator=self.request.user)
        except Question.DoesNotExist:
            raise Http404
        serializer.save(question=question)
