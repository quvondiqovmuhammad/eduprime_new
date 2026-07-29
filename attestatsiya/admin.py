from django.contrib import admin
from .models import (
    AttestatsiyaTest, AttestatsiyaQuestion, AttestatsiyaAnswer, 
    AttestatsiyaTestAttempt, AttestatsiyaStudentAnswer, 
    AttestatsiyaTestResult, AttestatsiyaLesson
)

class AnswerInline(admin.TabularInline):
    model = AttestatsiyaAnswer
    extra = 4

class AnswerAdmin(admin.ModelAdmin):
    list_display = ['question', 'text', 'is_correct']
    list_filter = ['is_correct', 'question__test']
    search_fields = ['text', 'question__text']

class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'test', 'order']
    list_filter = ['test']
    search_fields = ['text']
    inlines = [AnswerInline]

class TestAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject_name', 'author', 'price', 'time_limit', 'status']
    list_filter = ['subject_name', 'status']
    search_fields = ['title', 'subject_name']

class TestAttemptAdmin(admin.ModelAdmin):
    list_display = ['student', 'test', 'started_at', 'completed_at', 'score', 'is_passed', 'is_submitted']
    list_filter = ['test', 'is_submitted', 'is_passed']
    search_fields = ['student__username', 'test__title']
    readonly_fields = ['started_at']

class TestResultAdmin(admin.ModelAdmin):
    list_display = ['attempt', 'percentage', 'correct_count', 'incorrect_count', 'graded_at']
    list_filter = ['percentage']
    search_fields = ['attempt__student__username', 'attempt__test__title']

admin.site.register(AttestatsiyaTest, TestAdmin)
admin.site.register(AttestatsiyaQuestion, QuestionAdmin)
admin.site.register(AttestatsiyaAnswer, AnswerAdmin)
admin.site.register(AttestatsiyaTestAttempt, TestAttemptAdmin)
admin.site.register(AttestatsiyaStudentAnswer)
admin.site.register(AttestatsiyaTestResult, TestResultAdmin)
admin.site.register(AttestatsiyaLesson)
