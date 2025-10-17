from rest_framework import generics
from .models import Quiz
from .serializers import QuizSerializer


class QuizView(generics.ListCreateAPIView):
    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer
