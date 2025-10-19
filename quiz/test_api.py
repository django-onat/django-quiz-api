import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from quiz.models import Quiz, Question, Answer, QuizInvitation, QuizSession, QuizResponse

"""
For the API tests, I omitted testing things that drf already promises and mapped the functional requirements 1:1
for each test case
"""

User = get_user_model()


@pytest.fixture
def creator():
    return User.objects.create_user(username='creator', email='creator@test.com', password='testpass123')


@pytest.fixture
def participant():
    return User.objects.create_user(username='participant', email='participant@test.com', password='testpass123')


@pytest.fixture
def creator_client(creator):
    client = APIClient()
    client.force_authenticate(user=creator)
    return client


@pytest.fixture
def participant_client(participant):
    client = APIClient()
    client.force_authenticate(user=participant)
    return client


@pytest.mark.django_db
class TestQuizCreator:
    """Tests for quiz creator functional requirements"""

    def test_creator_can_build_quiz(self, creator_client, creator):
        """As a quiz creator, I want to build a quiz"""
        # Create quiz
        url = reverse('quiz-list')
        payload = {'title': 'Math Quiz', 'description': 'Put your math knowledge through this challenging test'}
        response = creator_client.post(url, payload, format='json')
        assert response.status_code == 201
        quiz_id = response.json()['id']

        # Confirm quiz creation
        quiz = Quiz.objects.get(id=quiz_id)
        assert quiz.creator == creator
        assert quiz.title == 'Math Quiz'

        # Add question
        question_url = reverse('question-list', kwargs={'quiz_pk': quiz_id})
        question_payload = {'text': 'What is 2+2?', 'order': 1}
        response = creator_client.post(question_url, question_payload, format='json')
        assert response.status_code == 201
        question_id = response.json()['id']

        # Add answer
        answer_url = reverse('answer-list', kwargs={'quiz_pk': quiz_id, 'question_pk': question_id})
        answer_payload = {'text': '4', 'is_correct': True}
        response = creator_client.post(answer_url, answer_payload, format='json')
        assert response.status_code == 201

    def test_creator_can_check_progress(self, creator_client, creator):
        """As a quiz creator, I want to check up on the progress of the quiz"""
        quiz = Quiz.objects.create(title='Math Quiz', description='Difficult Math Questions', creator=creator)

        # Create two participant.
        completed_participant = User.objects.create_user(username='completed', email='completed@test.com',
                                                         password='pass')
        active_participant = User.objects.create_user(username='active', email='active@test.com', password='pass')

        # Create invitations two accepted and one pending
        completed_invitation = QuizInvitation.objects.create(quiz=quiz, participant_email=completed_participant.email,
                                                             accepted_by=completed_participant)
        active_invitation = QuizInvitation.objects.create(quiz=quiz, participant_email=active_participant.email,
                                                          accepted_by=active_participant)
        QuizInvitation.objects.create(quiz=quiz, participant_email='pending@test.com')  # Not accepted

        # Create sessions one completed and one in progress, we're not actually making them take the quiz
        QuizSession.objects.create(quiz=quiz, participant=completed_participant, invitation=completed_invitation,
                                   score=100.0, completed_at=timezone.now())
        QuizSession.objects.create(quiz=quiz, participant=active_participant,
                                   invitation=active_invitation)  # In progress

        # Check the progress
        url = reverse('quiz-progress', kwargs={'quiz_pk': quiz.id})
        response = creator_client.get(url)

        assert response.status_code == 200
        data = response.json()

        assert data['total_invitations'] == 3
        assert data['accepted_invitations'] == 2
        assert data['total_sessions'] == 2
        assert data['completed_sessions'] == 1

    def test_creator_can_check_scores(self, creator_client, creator):
        """As a quiz creator, I want to check up on the scores of the quiz"""
        quiz = Quiz.objects.create(title='Math Quiz', description='Very Difficult Math stuff', creator=creator)
        question = Question.objects.create(quiz=quiz, text='Which one of these is the smallest even prime number',
                                           order=1)
        Answer.objects.create(question=question, text='2', is_correct=True)

        # Create completed sessions with different scores
        top_scorer = User.objects.create_user(username='top_scorer', email='top@test.com', password='pass')
        second_place = User.objects.create_user(username='second_place', email='second@test.com', password='pass')

        top_invitation = QuizInvitation.objects.create(quiz=quiz, participant_email=top_scorer.email,
                                                       accepted_by=top_scorer)
        second_invitation = QuizInvitation.objects.create(quiz=quiz, participant_email=second_place.email,
                                                          accepted_by=second_place)

        now = timezone.now()
        QuizSession.objects.create(quiz=quiz, participant=top_scorer, invitation=top_invitation, score=100.0,
                                   completed_at=now)
        QuizSession.objects.create(quiz=quiz, participant=second_place, invitation=second_invitation, score=80.0,
                                   completed_at=now)

        # Check scores, should return the highest score first as we build the view that way
        url = reverse('quiz-scores', kwargs={'quiz_pk': quiz.id})
        response = creator_client.get(url)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]['participant_email'] == 'top@test.com'
        assert data[0]['score'] == 100.0
        assert data[1]['participant_email'] == 'second@test.com'
        assert data[1]['score'] == 80.0

    def test_creator_only_sees_own_quizzes(self, creator_client, creator):
        """As a quiz creator, I want to only see quizzes relevant to me"""
        my_quiz = Quiz.objects.create(title='Algebra Quiz', description='Test algebra skills', creator=creator)

        other_creator = User.objects.create_user(username='other', password='pass')
        other_quiz = Quiz.objects.create(title='Geometry Quiz', description='Test geometry skills',
                                         creator=other_creator)

        # List quizzes that is only created by me
        list_url = reverse('quiz-list')
        response = creator_client.get(list_url)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['id'] == str(my_quiz.id)
        assert data[0]['title'] == 'Algebra Quiz'

        # Try to access other others quizzes
        detail_url = reverse('quiz-detail', kwargs={'pk': other_quiz.id})
        response = creator_client.get(detail_url)
        assert response.status_code == 404

        # Try to delete others quizzes
        response = creator_client.delete(detail_url)
        assert response.status_code == 404
        assert Quiz.objects.filter(id=other_quiz.id).exists()  # to ensure it still exist on the DB


@pytest.mark.django_db
class TestQuizParticipant:
    """Tests for quiz participant functional requirements"""

    def test_participant_can_accept_invitation(self, participant_client, participant, creator):
        """As a quiz participant, I want to accept an invitation"""
        quiz = Quiz.objects.create(title='Math Quiz', description='Difficult Math Questions', creator=creator)
        QuizInvitation.objects.create(quiz=quiz, participant_email=participant.email)

        # Accept invitation
        url = reverse('accept-invitation', kwargs={'quiz_pk': quiz.id})
        response = participant_client.post(url)

        assert response.status_code == 200
        data = response.json()
        assert data['message'] == 'Invitation accepted'
        assert data['quiz_title'] == 'Math Quiz'

        # Verify invitation was accepted
        invitation = QuizInvitation.objects.get(quiz=quiz, participant_email=participant.email)
        assert invitation.accepted_by == participant

    def test_participant_can_take_quiz(self, participant_client, participant, creator):
        """As a quiz participant, I want to participate in the quiz"""
        # Setup quiz
        quiz = Quiz.objects.create(title='Math Quiz', description='Difficult Math Questions', creator=creator)
        question = Question.objects.create(quiz=quiz, text='What is 2+2?', order=1)
        correct_answer = Answer.objects.create(question=question, text='4', is_correct=True)
        Answer.objects.create(question=question, text='5', is_correct=False)

        # Create and accept invitation
        invitation = QuizInvitation.objects.create(
            quiz=quiz,
            participant_email=participant.email,
            accepted_by=participant
        )

        # Start quiz
        start_url = reverse('start-quiz', kwargs={'quiz_pk': quiz.id})
        response = participant_client.post(start_url)
        assert response.status_code == 200
        session_id = response.json()['session_id']

        # Submit answer
        submit_url = reverse('submit-answer', kwargs={'session_pk': session_id})
        response = participant_client.post(submit_url, {
            'question_id': str(question.id),
            'answer_id': str(correct_answer.id)
        }, format='json')
        assert response.status_code == 201

        # Complete quiz
        complete_url = reverse('complete-quiz', kwargs={'session_pk': session_id})
        response = participant_client.post(complete_url)
        assert response.status_code == 200
        data = response.json()
        assert data['score'] == 100.0
        assert data['correct_answers'] == 1
        assert data['total_questions'] == 1

    def test_participant_can_view_result(self, participant_client, participant, creator):
        """As a quiz participant, I want to check up on my result"""
        quiz = Quiz.objects.create(title='Math Quiz', description='Difficult Math Questions', creator=creator)
        question = Question.objects.create(quiz=quiz, text='What is 2+2?', order=1)
        correct_answer = Answer.objects.create(question=question, text='4', is_correct=True)

        invitation = QuizInvitation.objects.create(
            quiz=quiz,
            participant_email=participant.email,
            accepted_by=participant
        )

        # Create completed session with response
        session = QuizSession.objects.create(
            quiz=quiz,
            participant=participant,
            invitation=invitation,
            score=100.0,
            completed_at=timezone.now()
        )
        QuizResponse.objects.create(session=session, question=question, answer=correct_answer)

        # Show result
        url = reverse('session-result', kwargs={'session_pk': session.id})
        response = participant_client.get(url)

        assert response.status_code == 200
        data = response.json()
        assert data['session_id'] == str(session.id)
        assert data['quiz_title'] == 'Math Quiz'
        assert data['score'] == 100.0
        assert data['correct_answers'] == 1
        assert data['total_questions'] == 1

    def test_participant_only_sees_own_invitations(self, participant_client, participant, creator):
        """As a quiz participant, I want to only see quizzes relevant to me"""
        # Create quizzes
        quiz1 = Quiz.objects.create(title='Algebra Quiz', description='Test algebra skills', creator=creator)
        quiz2 = Quiz.objects.create(title='Geometry Quiz', description='Test geometry skills', creator=creator)

        # Create invitations
        QuizInvitation.objects.create(quiz=quiz1, participant_email=participant.email)
        QuizInvitation.objects.create(quiz=quiz2, participant_email='leibniz@qaas.com')

        # List my quizzes
        url = reverse('participant-quizzes')
        response = participant_client.get(url)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['title'] == 'Algebra Quiz'
        assert data[0]['quiz_id'] == str(quiz1.id)
