from django.contrib import admin
from .models import Test, Question, Answer, TestResult, StudentAnswer, TestPurchase


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 4


@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'price', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'author__username', 'author__first_name')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'test', 'order')
    list_filter = ('test',)
    inlines = [AnswerInline]


@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    list_display = ('student', 'test', 'percentage', 'completed_at')
    list_filter = ('test', 'completed_at')
    search_fields = ('student__username', 'test__title')


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ('result', 'question', 'selected_option', 'is_correct')
    list_filter = ('is_correct',)


@admin.register(TestPurchase)
class TestPurchaseAdmin(admin.ModelAdmin):
    list_display = ('student', 'test', 'amount', 'purchased_at')
    list_filter = ('purchased_at',)
    search_fields = ('student__username', 'test__title')
