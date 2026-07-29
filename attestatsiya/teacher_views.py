from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction as db_transaction
from django.db.models import F

from .models import AttestatsiyaTest, AttestatsiyaQuestion, AttestatsiyaTestAttempt, AttestatsiyaTestResult, AttestatsiyaLesson
from .forms import AttestatsiyaTestForm, AttestatsiyaQuestionForm, AnswerFormSet, AttestatsiyaLessonForm

@login_required
def teacher_test_create_view(request):
    # Ensure user is a teacher
    if request.user.user_type != 'teacher' and not request.user.is_staff:
        raise PermissionDenied("Sizda test yaratish huquqi yo'q.")

    if request.method == 'POST':
        form = AttestatsiyaTestForm(request.POST, request.FILES, teacher=request.user)
        if form.is_valid():
            test = form.save(commit=False)
            test.author = request.user
            test.save()
            messages.success(request, "Test muvaffaqiyatli yaratildi. Endi savollar qo'shishingiz mumkin.")
            return redirect('attestatsiya:teacher:test_edit', test_id=test.id)
    else:
        form = AttestatsiyaTestForm(teacher=request.user)

    return render(request, 'teacher/test_form.html', {'form': form, 'title': 'Yangi Test Yaratish'})

@login_required
def teacher_test_edit_view(request, test_id):
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    if request.method == 'POST':
        form = AttestatsiyaTestForm(request.POST, request.FILES, instance=test, teacher=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Test ma'lumotlari yangilandi.")
            return redirect('attestatsiya:teacher:test_edit', test_id=test.id)
    else:
        form = AttestatsiyaTestForm(instance=test, teacher=request.user)

    questions = test.questions.all().prefetch_related('answers')

    return render(request, 'teacher/test_form.html', {
        'form': form, 
        'test': test, 
        'questions': questions,
        'title': 'Testni Tahrirlash'
    })

@login_required
def teacher_question_create_view(request, test_id):
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    if request.method == 'POST':
        q_form = AttestatsiyaQuestionForm(request.POST, request.FILES)
        a_formset = AnswerFormSet(request.POST)

        if q_form.is_valid() and a_formset.is_valid():
            question = q_form.save(commit=False)
            question.test = test
            # Avtomatik tartib raqami
            question.order = test.questions.count() + 1 if not question.order else question.order
            question.save()

            a_formset.instance = question
            a_formset.save()

            messages.success(request, "Savol va javoblar muvaffaqiyatli qo'shildi.")
            return redirect('attestatsiya:teacher:test_edit', test_id=test.id)
    else:
        q_form = AttestatsiyaQuestionForm()
        a_formset = AnswerFormSet()

    return render(request, 'teacher/question_form.html', {
        'q_form': q_form, 
        'a_formset': a_formset, 
        'test': test
    })

@login_required
def teacher_test_delete_view(request, test_id):
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    if request.method == 'POST':
        if test.attempts.exists():
            test.status = 'inactive'
            test.save(update_fields=['status'])
            messages.info(request, "Bu testni o'quvchilar yechgani sababli u butunlay o'chirilmadi, faqat faolsizlantirildi (arxiflandi).")
        else:
            test.delete()
            messages.success(request, "Test muvaffaqiyatli o'chirildi.")
        return redirect('users:teacher_dashboard')

    return render(request, 'teacher/confirm_delete.html', {
        'object': test, 
        'title': 'Testni o\'chirish',
        'cancel_url': reverse('users:teacher_dashboard')
    })

@login_required
def teacher_question_delete_view(request, question_id):
    question = get_object_or_404(AttestatsiyaQuestion, id=question_id, test__author=request.user)
    test_id = question.test.id

    if request.method == 'POST':
        with db_transaction.atomic():
            deleted_order = question.order
            question.delete()
            # Safely reorder the remaining questions to avoid gaps
            AttestatsiyaQuestion.objects.filter(
                test_id=test_id,
                order__gt=deleted_order
            ).update(order=F('order') - 1)

        messages.success(request, "Savol muvaffaqiyatli o'chirildi.")
        return redirect('attestatsiya:teacher:test_edit', test_id=test_id)

    return render(request, 'teacher/confirm_delete.html', {
        'object': question, 
        'title': 'Savolni o\'chirish',
        'cancel_url': reverse('attestatsiya:teacher:test_edit', kwargs={'test_id': test_id})
    })

@login_required
def teacher_lesson_create_view(request, test_id):
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    if request.method == 'POST':
        form = AttestatsiyaLessonForm(request.POST, request.FILES)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.test = test
            lesson.save()
            messages.success(request, "Video dars muvaffaqiyatli qo'shildi.")
            return redirect('attestatsiya:teacher:test_edit', test_id=test.id)
    else:
        form = AttestatsiyaLessonForm()

    return render(request, 'teacher/lesson_form.html', {'form': form, 'test': test, 'title': "Dars qo'shish"})

@login_required
def teacher_test_results_view(request, test_id):
    # Ensure the test belongs to the logged-in teacher
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    # Fetch all test attempts with results, ordered by highest percentage
    attempts = AttestatsiyaTestAttempt.objects.filter(
        test=test,
        is_submitted=True
    ).select_related('student', 'result').order_by('-result__percentage', '-completed_at')

    # Calculate basic statistics
    total_taken = attempts.count()
    percentages = [a.result.percentage for a in attempts if a.result]
    avg_score = sum(percentages) / len(percentages) if percentages else 0

    return render(request, 'teacher/test_results.html', {
        'test': test,
        'attempts': attempts,
        'total_taken': total_taken,
        'avg_score': round(avg_score, 1)
    })
