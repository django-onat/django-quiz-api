from django.contrib import admin

from .models import Quiz, Question, Answer, QuizInvitation, QuizSession, QuizResponse


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 2


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    """
    We cannot use nested inlines with django admin interface, apparently there are libraries that can help with that
    however I didn't had the time to work on that part even more.
    """
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = [AnswerInline]


admin.site.register(Answer)
admin.site.register(QuizInvitation)
admin.site.register(QuizSession)
admin.site.register(QuizResponse)
