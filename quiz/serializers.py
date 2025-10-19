from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Quiz, Question, Answer, QuizInvitation, QuizSession

User = get_user_model()


class AnswerSerializer(serializers.ModelSerializer):
    """For creators, includes is_correct field"""

    class Meta:
        model = Answer
        fields = ['id', 'text', 'is_correct']


class QuestionSerializer(serializers.ModelSerializer):
    """
    Uses AnswerSerializer to show all answers and includes whether they're correct.
    Only difference with ParticipantQuestionSerializer is that this one does include correct answers.
    """
    answers = AnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'text', 'order', 'answers']


class QuizSerializer(serializers.ModelSerializer):
    """
    Complete quiz view for creators.
    Includes everything, all questions and answers without omitting correct answers.
    """
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = ['id', 'title', 'description', 'created_at', 'questions']


class SendInvitationRequestSerializer(serializers.Serializer):
    """
    Convenience method for checking whether the invitations are actually an email and exist.
    """
    emails = serializers.ListField(child=serializers.EmailField(), min_length=1,
                                   error_messages={'min_length': 'Please provide at least one email address'})


class SendInvitationResponseSerializer(serializers.ModelSerializer):
    """
    Protects id and email from being modified.
    """
    email = serializers.EmailField(source='participant_email', read_only=True)

    class Meta:
        model = QuizInvitation
        fields = ['id', 'email']
        read_only_fields = ['id', 'email']


class ParticipantQuizSerializer(serializers.ModelSerializer):
    """
    This serializer returns the data that is allowed for the participant to see.
    Has two calculated fields: 'accepted' checks whether the invitation was accepted,
    and 'status' checks the current state of the quiz session.
    """
    quiz_id = serializers.UUIDField(source='quiz.id', read_only=True)
    title = serializers.CharField(source='quiz.title', read_only=True)
    description = serializers.CharField(source='quiz.description', read_only=True)
    invited_at = serializers.DateTimeField(source='created_at', read_only=True)
    accepted = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = QuizInvitation
        fields = ['quiz_id', 'title', 'description', 'invited_at', 'accepted', 'status']

    def get_accepted(self, obj):
        return obj.accepted_by is not None

    def get_status(self, obj):
        if not obj.accepted_by:
            return 'pending_acceptance'
        request = self.context.get('request')
        if not request:
            return 'not_started'
        try:
            session = QuizSession.objects.get(quiz=obj.quiz, participant=request.user)
            return 'completed' if session.completed_at else 'in_progress'
        except QuizSession.DoesNotExist:
            return 'not_started'


class ParticipantAnswerSerializer(serializers.ModelSerializer):
    """
    Same as the Answer serializer, however we hide is_correct to prevent the participant
    from accessing the correct answers.
    """

    class Meta:
        model = Answer
        fields = ['id', 'text']


class ParticipantQuestionSerializer(serializers.ModelSerializer):
    """
    This is used to serialize the questions but hides the correct answers
    as it uses ParticipantAnswerSerializer.
    """
    answers = ParticipantAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'text', 'order', 'answers']


class StartQuizResponseSerializer(serializers.Serializer):
    """
    Response data when a participant starts a quiz session.
    Includes session details and all questions without revealing correct answers.
    """
    session_id = serializers.UUIDField(read_only=True)
    quiz_id = serializers.UUIDField(read_only=True)
    quiz_title = serializers.CharField(read_only=True)
    quiz_description = serializers.CharField(read_only=True)
    questions = ParticipantQuestionSerializer(many=True, read_only=True)


class SubmitAnswerRequestSerializer(serializers.Serializer):
    """
    Convenience serializer for submitting an answer to a quiz question by participant.
    """
    question_id = serializers.UUIDField()
    answer_id = serializers.UUIDField()


class SubmitAnswerResponseSerializer(serializers.Serializer):
    """
    Convenience serializer to create response after successfully submitting an answer.
    """
    message = serializers.CharField(read_only=True)
    question_id = serializers.UUIDField(read_only=True)


class QuizProgressResponseSerializer(serializers.Serializer):
    """
    Progress statistics for quiz creators to track invitation acceptance and completion rates.
    """
    total_invitations = serializers.IntegerField(read_only=True)
    accepted_invitations = serializers.IntegerField(read_only=True)
    total_sessions = serializers.IntegerField(read_only=True)
    completed_sessions = serializers.IntegerField(read_only=True)


class QuizScoreSerializer(serializers.ModelSerializer):
    """
    Displays completed quiz sessions with scores and participant details.
    Used by quiz creators to view results sorted by highest score.
    """
    participant_email = serializers.EmailField(source='participant.email', read_only=True)
    participant_username = serializers.CharField(source='participant.username', read_only=True)
    correct_answers = serializers.IntegerField(read_only=True)
    total_questions = serializers.IntegerField(read_only=True)

    class Meta:
        model = QuizSession
        fields = ['participant_email', 'participant_username', 'score', 'correct_answers', 'total_questions',
                  'completed_at']


class RegisterSerializer(serializers.ModelSerializer):
    """
    Custom create method to register user and hash the password correctly. Relies on django user model.
    """
    password = serializers.CharField(write_only=True)

    def create(self, validated_data):
        user = User.objects.create_user(username=validated_data['username'], email=validated_data['email'],
                                        password=validated_data['password'])
        return user

    class Meta:
        model = User
        fields = ['username', 'email', 'password']


class UserSerializer(serializers.ModelSerializer):
    """
    Returns Django user details (to use in a profile page for example).
    """

    class Meta:
        model = User
        fields = ['username', 'email', 'date_joined']
        read_only_fields = ['date_joined']
