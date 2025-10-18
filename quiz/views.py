from django.shortcuts import get_object_or_404
from django.db import IntegrityError
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Quiz, Question, Answer, QuizInvitation
from .serializers import (
    QuizSerializer, QuestionSerializer, AnswerSerializer, QuizInvitationSerializer,
    SendInvitationRequestSerializer, SendInvitationResponseSerializer,
    ParticipantQuizSerializer, AcceptInvitationResponseSerializer
)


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
        quiz = get_object_or_404(Quiz, id=quiz_id, creator=self.request.user)
        serializer.save(quiz=quiz)


class AnswerView(generics.ListCreateAPIView):
    serializer_class = AnswerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        question_id = self.kwargs['question_pk']
        return Answer.objects.filter(question_id=question_id, question__quiz__creator=self.request.user)

    def perform_create(self, serializer):
        question_id = self.kwargs['question_pk']
        question = get_object_or_404(
            Question.objects.select_related('quiz'),
            id=question_id,
            quiz__creator=self.request.user
        )
        serializer.save(question=question)


class SendInvitationView(APIView):
    """Creator sends invitations to participants"""
    permission_classes = [IsAuthenticated]

    def post(self, request, quiz_pk):
        quiz = get_object_or_404(Quiz, pk=quiz_pk, creator=request.user)

        request_serializer = SendInvitationRequestSerializer(data=request.data)
        if not request_serializer.is_valid():
            return Response(request_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        emails = request_serializer.validated_data['emails']

        invitations = []
        errors = []

        for email in emails:
            try:
                invitation = QuizInvitation.objects.create(
                    quiz=quiz,
                    participant_email=email
                )
                invitation_data = SendInvitationResponseSerializer(invitation).data
                invitations.append(invitation_data)
            except IntegrityError:
                errors.append({
                    'email': email,
                    'error': 'Already invited to this quiz'
                })

        response_data = {
            'message': f'Sent {len(invitations)} invitation(s)',
            'invitations': invitations
        }

        if errors:
            response_data['errors'] = errors

        if len(invitations) == 0:
            return Response(response_data, status=status.HTTP_400_BAD_REQUEST)

        return Response(response_data, status=status.HTTP_201_CREATED)


class AcceptInvitationView(APIView):
    """Participant accepts a quiz invitation"""
    permission_classes = [IsAuthenticated]

    def post(self, request, token):
        invitation = get_object_or_404(QuizInvitation, token=token)

        if invitation.participant_email != request.user.email:
            return Response(
                {'error': 'This invitation was not sent to your email address'},
                status=status.HTTP_403_FORBIDDEN
            )

        if invitation.accepted:
            return Response(
                {'error': 'Invitation already accepted'},
                status=status.HTTP_400_BAD_REQUEST
            )

        invitation.accepted = True
        invitation.accepted_by = request.user
        invitation.save()

        response_data = {
            'message': 'Invitation accepted',
            'quiz_id': invitation.quiz.id,
            'quiz_title': invitation.quiz.title,
            'quiz_description': invitation.quiz.description
        }
        serializer = AcceptInvitationResponseSerializer(response_data)
        return Response(serializer.data)


class ParticipantQuizzesView(generics.ListAPIView):
    """List quizzes that the authenticated user has been invited to"""
    serializer_class = ParticipantQuizSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return QuizInvitation.objects.filter(
            accepted_by=self.request.user,
            accepted=True
        ).select_related('quiz')
