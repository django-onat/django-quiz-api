from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Quiz, Question, Answer, QuizInvitation, QuizSession, QuizResponse

User = get_user_model()
from .serializers import (
    QuizSerializer, QuestionSerializer, AnswerSerializer,
    SendInvitationRequestSerializer, SendInvitationResponseSerializer,
    ParticipantQuizSerializer,
    StartQuizResponseSerializer, SubmitAnswerRequestSerializer,
    SubmitAnswerResponseSerializer, QuizProgressResponseSerializer, QuizScoreSerializer,
    RegisterSerializer, UserSerializer
)


class QuizView(generics.ListCreateAPIView):
    """List and create quizzes for the authenticated creator"""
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


class QuestionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = 'question_pk'

    def get_queryset(self):
        return Question.objects.filter(quiz__creator=self.request.user).prefetch_related('answers')


class AnswerView(generics.ListCreateAPIView):
    serializer_class = AnswerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        quiz_id = self.kwargs['quiz_pk']
        question_id = self.kwargs['question_pk']
        return Answer.objects.filter(
            question_id=question_id,
            question__quiz_id=quiz_id,
            question__quiz__creator=self.request.user
        )

    def perform_create(self, serializer):
        quiz_id = self.kwargs['quiz_pk']
        question_id = self.kwargs['question_pk']
        question = get_object_or_404(
            Question.objects.select_related('quiz'),
            id=question_id,
            quiz_id=quiz_id,
            quiz__creator=self.request.user
        )
        serializer.save(question=question)


class AnswerDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AnswerSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = 'answer_pk'

    def get_queryset(self):
        return Answer.objects.filter(question__quiz__creator=self.request.user)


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
                # We would normally send an invitation token link via email here. I haven't set this flow up, considering
                # it would be out of the scope of the assignment.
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

    def post(self, request, quiz_pk):
        invitation = get_object_or_404(
            QuizInvitation,
            quiz_id=quiz_pk,
            participant_email=request.user.email,
            accepted_by__isnull=True
        )

        invitation.accepted_by = request.user
        invitation.save()

        return Response({
            'message': 'Invitation accepted',
            'quiz_id': invitation.quiz.id,
            'quiz_title': invitation.quiz.title,
            'quiz_description': invitation.quiz.description
        })


class ParticipantQuizzesView(generics.ListAPIView):
    """List quizzes that the authenticated user has been invited to"""
    serializer_class = ParticipantQuizSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return QuizInvitation.objects.filter(
            participant_email=self.request.user.email
        ).select_related('quiz')


class StartQuizView(APIView):
    """Participant starts a quiz"""
    permission_classes = [IsAuthenticated]

    def post(self, request, quiz_pk):
        invitation = QuizInvitation.objects.filter(
            quiz_id=quiz_pk,
            accepted_by=request.user
        ).first()

        if not invitation:
            return Response(
                {'error': 'You haven\'t accepted this quiz invitation'},
                status=status.HTTP_403_FORBIDDEN
            )

        session = QuizSession.objects.filter(
            quiz_id=quiz_pk,
            participant=request.user
        ).first()

        if session and session.completed_at:
            return Response(
                {'error': 'Quiz already completed'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not session:
            session = QuizSession.objects.create(
                quiz_id=quiz_pk,
                participant=request.user,
                invitation=invitation
            )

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
        return Response(serializer.data)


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
            completed_at__isnull=True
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
            QuizSession.objects.select_related('quiz'),
            pk=session_pk,
            participant=request.user,
            completed_at__isnull=True
        )

        score_data = session.calculate_score()

        session.score = score_data['score']
        session.completed_at = timezone.now()
        session.save()

        return Response({
            'message': 'Quiz completed',
            'score': score_data['score'],
            'correct_answers': score_data['correct_answers'],
            'total_questions': score_data['total_questions']
        })


class QuizProgressView(APIView):
    """Creator views progress statistics for their quiz"""
    permission_classes = [IsAuthenticated]

    def get(self, request, quiz_pk):
        quiz = get_object_or_404(Quiz, pk=quiz_pk, creator=request.user)

        stats = quiz.invitations.aggregate(
            total_invitations=Count('id'),
            accepted_invitations=Count('id', filter=Q(accepted_by__isnull=False))
        )

        sessions = quiz.sessions.aggregate(
            total_sessions=Count('id'),
            completed_sessions=Count('id', filter=Q(completed_at__isnull=False))
        )

        response_data = {
            'total_invitations': stats['total_invitations'],
            'accepted_invitations': stats['accepted_invitations'],
            'total_sessions': sessions['total_sessions'],
            'completed_sessions': sessions['completed_sessions']
        }

        serializer = QuizProgressResponseSerializer(response_data)
        return Response(serializer.data)


class QuizScoresView(generics.ListAPIView):
    """Creator views completed quiz sessions and their scores"""
    serializer_class = QuizScoreSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        quiz_pk = self.kwargs['quiz_pk']

        return QuizSession.objects.filter(
            quiz_id=quiz_pk,
            quiz__creator=self.request.user,
            completed_at__isnull=False
        ).select_related('participant').annotate(
            correct_answers=Count('responses', filter=Q(responses__answer__is_correct=True)),
            total_questions=Count('quiz__questions', distinct=True)
        ).order_by('-score', 'completed_at')


class SessionResultView(APIView):
    """Participant retrieves their completed quiz session with score"""
    permission_classes = [IsAuthenticated]

    def get(self, request, session_pk):
        session = get_object_or_404(
            QuizSession.objects.select_related('quiz'),
            pk=session_pk,
            participant=request.user,
            completed_at__isnull=False  # Only show completed sessions
        )

        score_data = session.calculate_score()

        return Response({
            'session_id': session.id,
            'quiz_title': session.quiz.title,
            'score': score_data['score'],
            'correct_answers': score_data['correct_answers'],
            'total_questions': score_data['total_questions'],
            'completed_at': session.completed_at
        })


class RegisterView(generics.CreateAPIView):
    """User registration endpoint"""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class CurrentUserView(generics.RetrieveAPIView):
    """Get current authenticated user's profile"""
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user
