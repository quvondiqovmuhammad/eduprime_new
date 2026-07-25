from django.contrib import admin
from .models import (
    AttestatsiyaTest, AttestatsiyaQuestion, AttestatsiyaAnswer, 
    AttestatsiyaResult, AttestatsiyaStudentAnswer, 
    AttestatsiyaPurchase, AttestatsiyaLesson
)

class AnswerInline(admin.TabularInline):
    model = AttestatsiyaAnswer
    extra = 4

class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'test', 'order']
    list_filter = ['test']
    inlines = [AnswerInline]

class TestAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject_name', 'author', 'price', 'time_limit', 'status', 'is_active']
    list_filter = ['subject_name', 'status', 'is_active']
    search_fields = ['title', 'subject_name']

admin.site.register(AttestatsiyaTest, TestAdmin)
admin.site.register(AttestatsiyaQuestion, QuestionAdmin)
admin.site.register(AttestatsiyaResult)
admin.site.register(AttestatsiyaStudentAnswer)
admin.site.register(AttestatsiyaPurchase)
admin.site.register(AttestatsiyaLesson)
