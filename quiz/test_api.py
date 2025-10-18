import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from quiz.models import Quiz, Question

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user(username='testuser', password='testpass123')


@pytest.fixture
def api_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
class TestQuizAPI:
    def test_user_only_sees_own_quizzes(self, api_client, user):
        other_user = User.objects.create_user(username='otheruser', password='otherpass123')

        Quiz.objects.create(title='My Quiz 1', description='Mine', creator=user)
        Quiz.objects.create(title='My Quiz 2', description='Mine', creator=user)
        Quiz.objects.create(title='Other Quiz', description='Not mine', creator=other_user)

        url = reverse('quiz-list')
        response = api_client.get(url)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        titles = [quiz['title'] for quiz in data]
        assert 'My Quiz 1' in titles
        assert 'My Quiz 2' in titles
        assert 'Other Quiz' not in titles

    def test_creator_auto_assigned_on_creation(self, api_client, user):
        url = reverse('quiz-list')
        payload = {'title': 'Test Quiz', 'description': 'Test description'}
        response = api_client.post(url, payload, format='json')

        assert response.status_code == 201
        data = response.json()
        assert data['creator'] == user.id

        quiz = Quiz.objects.get(id=data['id'])
        assert quiz.creator == user

    def test_cannot_access_other_user_quiz(self, api_client, user):
        other_user = User.objects.create_user(username='otheruser', password='otherpass123')
        quiz = Quiz.objects.create(title='Other Quiz', description='Not mine', creator=other_user)

        url = reverse('quiz-detail', kwargs={'pk': quiz.id})
        response = api_client.get(url)

        assert response.status_code == 404

    def test_cannot_update_other_user_quiz(self, api_client, user):
        other_user = User.objects.create_user(username='otheruser', password='otherpass123')
        quiz = Quiz.objects.create(title='Other Quiz', description='Not mine', creator=other_user)

        url = reverse('quiz-detail', kwargs={'pk': quiz.id})
        payload = {'title': 'Hacked Title', 'description': 'Hacked'}
        response = api_client.put(url, payload, format='json')

        assert response.status_code == 404
        quiz.refresh_from_db()
        assert quiz.title == 'Other Quiz'

    def test_cannot_delete_other_user_quiz(self, api_client, user):
        other_user = User.objects.create_user(username='otheruser', password='otherpass123')
        quiz = Quiz.objects.create(title='Other Quiz', description='Not mine', creator=other_user)

        url = reverse('quiz-detail', kwargs={'pk': quiz.id})
        response = api_client.delete(url)

        assert response.status_code == 404
        assert Quiz.objects.filter(id=quiz.id).exists()

    def test_creator_can_add_questions_to_quiz(self, api_client, user):
        quiz = Quiz.objects.create(title='My Quiz', description='Test', creator=user)
        url = reverse('question-list', kwargs={'quiz_pk': quiz.id})
        payload = {'text': 'What is 2+2?', 'order': 1}
        response = api_client.post(url, payload, format='json')

        assert response.status_code == 201
        data = response.json()
        assert data['text'] == 'What is 2+2?'
        assert data['order'] == 1
        assert quiz.questions.count() == 1

    def test_cannot_add_questions_to_other_user_quiz(self, api_client, user):
        other_user = User.objects.create_user(username='otheruser', password='otherpass123')
        quiz = Quiz.objects.create(title='Other Quiz', description='Test', creator=other_user)
        url = reverse('question-list', kwargs={'quiz_pk': quiz.id})
        payload = {'text': 'What is 2+2?', 'order': 1}
        response = api_client.post(url, payload, format='json')

        assert response.status_code == 404
        assert quiz.questions.count() == 0

    def test_creator_can_add_answers_to_question(self, api_client, user):
        quiz = Quiz.objects.create(title='My Quiz', description='Test', creator=user)
        question = Question.objects.create(quiz=quiz, text='What is 2+2?', order=1)
        url = reverse('answer-list', kwargs={'question_pk': question.id})
        payload = {'text': '4', 'is_correct': True}
        response = api_client.post(url, payload, format='json')

        assert response.status_code == 201
        data = response.json()
        assert data['text'] == '4'
        assert data['is_correct'] is True
        assert question.answers.count() == 1

    def test_cannot_add_answers_to_other_user_question(self, api_client, user):
        other_user = User.objects.create_user(username='otheruser', password='otherpass123')
        quiz = Quiz.objects.create(title='Other Quiz', description='Test', creator=other_user)
        question = Question.objects.create(quiz=quiz, text='What is 2+2?', order=1)
        url = reverse('answer-list', kwargs={'question_pk': question.id})
        payload = {'text': '4', 'is_correct': True}
        response = api_client.post(url, payload, format='json')

        assert response.status_code == 404
        assert question.answers.count() == 0

