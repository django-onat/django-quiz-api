from django.contrib import admin
from .models import Quiz, Question, Answer, QuizInvitation, QuizSession, QuizResponse


admin.site.register(Quiz)
admin.site.register(Question)
admin.site.register(Answer)
admin.site.register(QuizInvitation)
admin.site.register(QuizSession)
admin.site.register(QuizResponse)
