from django.shortcuts import get_object_or_404
from django.db import IntegrityError
from django.db.models import Count
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Quiz, Question, Answer, QuizInvitation, QuizSession, QuizResponse
from .serializers import (
    QuizSerializer, QuestionSerializer, AnswerSerializer, QuizInvitationSerializer,
    SendInvitationRequestSerializer, SendInvitationResponseSerializer,
    ParticipantQuizSerializer, AcceptInvitationResponseSerializer,
    StartQuizResponseSerializer, SubmitAnswerRequestSerializer,
    SubmitAnswerResponseSerializer, CompleteQuizResponseSerializer
)
from .services import QuizService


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


class StartQuizView(APIView):
    """Participant starts a quiz"""
    permission_classes = [IsAuthenticated]

    def post(self, request, quiz_pk):
        invitation = QuizInvitation.objects.filter(
            quiz_id=quiz_pk,
            accepted_by=request.user,
            accepted=True
        ).first()

        if not invitation:
            return Response(
                {'error': 'You don\'t have access to this quiz'},
                status=status.HTTP_403_FORBIDDEN
            )

        session = QuizSession.objects.filter(
            quiz_id=quiz_pk,
            participant=request.user
        ).first()

        if session and session.is_completed:
            return Response(
                {'error': 'Quiz already completed'},
                status=status.HTTP_400_BAD_REQUEST
            )

        created = False
        if not session:
            session = QuizSession.objects.create(
                quiz_id=quiz_pk,
                participant=request.user,
                invitation=invitation
            )
            created = True

        quiz = get_object_or_404(
            Quiz.objects.prefetch_related('questions__answers'),
            pk=quiz_pk
        )

        response_data = {
            'session_id': session.id,
            'quiz_id': quiz.id,
            'quiz_title': quiz.title,
            'quiz_description': quiz.description,
            'questions': quiz.questions.all()
        }

        serializer = StartQuizResponseSerializer(response_data)
        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(serializer.data, status=status_code)


class SubmitAnswerView(APIView):
    """Participant submits an answer to a question"""
    permission_classes = [IsAuthenticated]

    def post(self, request, session_pk):
        request_serializer = SubmitAnswerRequestSerializer(data=request.data)
        if not request_serializer.is_valid():
            return Response(request_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        question_id = request_serializer.validated_data['question_id']
        answer_id = request_serializer.validated_data['answer_id']

        session = get_object_or_404(
            QuizSession.objects.select_related('quiz'),
            pk=session_pk,
            participant=request.user,
            is_completed=False
        )

        question = get_object_or_404(
            Question,
            pk=question_id,
            quiz=session.quiz
        )

        answer = get_object_or_404(
            Answer,
            pk=answer_id,
            question_id=question_id
        )

        try:
            QuizResponse.objects.create(
                session=session,
                question=question,
                answer=answer
            )
        except IntegrityError:
            return Response(
                {'error': 'Question already answered'},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_data = {
            'message': 'Answer submitted',
            'question_id': question_id
        }
        serializer = SubmitAnswerResponseSerializer(response_data)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CompleteQuizView(APIView):
    """Participant completes a quiz and gets their score"""
    permission_classes = [IsAuthenticated]

    def post(self, request, session_pk):
        session = get_object_or_404(
            QuizSession.objects.select_related('quiz').annotate(
                total_questions=Count('quiz__questions')
            ),
            pk=session_pk,
            participant=request.user,
            is_completed=False
        )

        score_data = QuizService.calculate_score(session)

        session.score = score_data['score']
        session.is_completed = True
        session.completed_at = timezone.now()
        session.save()

        response_data = {
            'message': 'Quiz completed',
            'score': score_data['score'],
            'correct_answers': score_data['correct_answers'],
            'total_questions': score_data['total_questions']
        }

        serializer = CompleteQuizResponseSerializer(response_data)
        return Response(serializer.data, status=status.HTTP_200_OK)
