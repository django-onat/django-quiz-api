from rest_framework import serializers
from .models import Quiz, Question, Answer, QuizInvitation, QuizSession


class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = ['id', 'text', 'is_correct']


class QuestionSerializer(serializers.ModelSerializer):
    answers = AnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'text', 'order', 'answers']


class QuizSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = ['id', 'creator', 'title', 'description', 'created_at', 'questions']
        read_only_fields = ['creator']


class QuizInvitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuizInvitation
        fields = ['id', 'quiz', 'participant_email', 'token', 'accepted', 'accepted_by', 'created_at']
        read_only_fields = ['quiz', 'token', 'accepted', 'accepted_by', 'created_at']


class SendInvitationRequestSerializer(serializers.Serializer):
    emails = serializers.ListField(
        child=serializers.EmailField(),
        min_length=1,
        error_messages={
            'min_length': 'Please provide at least one email address'
        }
    )


class SendInvitationResponseSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='participant_email', read_only=True)

    class Meta:
        model = QuizInvitation
        fields = ['id', 'email', 'token']
        read_only_fields = ['id', 'email', 'token']


class ParticipantQuizSerializer(serializers.ModelSerializer):
    quiz_id = serializers.UUIDField(source='quiz.id', read_only=True)
    title = serializers.CharField(source='quiz.title', read_only=True)
    description = serializers.CharField(source='quiz.description', read_only=True)
    invited_at = serializers.DateTimeField(source='created_at', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = QuizInvitation
        fields = ['quiz_id', 'title', 'description', 'invited_at', 'status']

    def get_status(self, obj):
        try:
            session = QuizSession.objects.get(quiz=obj.quiz, participant=obj.accepted_by)
            return 'completed' if session.is_completed else 'in_progress'
        except QuizSession.DoesNotExist:
            return 'not_started'


class AcceptInvitationResponseSerializer(serializers.Serializer):
    message = serializers.CharField(read_only=True)
    quiz_id = serializers.UUIDField(read_only=True)
    quiz_title = serializers.CharField(read_only=True)
    quiz_description = serializers.CharField(read_only=True)


class ParticipantAnswerSerializer(serializers.ModelSerializer):
    """
    Serializes answers for quiz participants without revealing which answer is correct.
    Used during quiz taking to prevent cheating.
    """
    class Meta:
        model = Answer
        fields = ['id', 'text']


class ParticipantQuestionSerializer(serializers.ModelSerializer):
    """
    Serializes questions with their answers for quiz participants.
    Uses ParticipantAnswerSerializer to hide correct answer information.
    """
    answers = ParticipantAnswerSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'text', 'order', 'answers']


class StartQuizResponseSerializer(serializers.Serializer):
    session_id = serializers.UUIDField(read_only=True)
    quiz_id = serializers.UUIDField(read_only=True)
    quiz_title = serializers.CharField(read_only=True)
    quiz_description = serializers.CharField(read_only=True)
    questions = ParticipantQuestionSerializer(many=True, read_only=True)


class SubmitAnswerRequestSerializer(serializers.Serializer):
    question_id = serializers.UUIDField()
    answer_id = serializers.UUIDField()


class SubmitAnswerResponseSerializer(serializers.Serializer):
    message = serializers.CharField(read_only=True)
    question_id = serializers.UUIDField(read_only=True)


class CompleteQuizResponseSerializer(serializers.Serializer):
    message = serializers.CharField(read_only=True)
    score = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)
    correct_answers = serializers.IntegerField(read_only=True)
    total_questions = serializers.IntegerField(read_only=True)
