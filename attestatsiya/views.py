from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from .models import (
    AttestatsiyaTest, AttestatsiyaQuestion, AttestatsiyaAnswer, 
    AttestatsiyaResult, AttestatsiyaStudentAnswer, AttestatsiyaPurchase
)

@login_required
def test_list_view(request):
    tests = AttestatsiyaTest.objects.filter(is_active=True, status='active').order_by('-created_at')
    return render(request, 'attestatsiya/test_list.html', {'tests': tests})

@login_required
def test_detail_view(request, test_id):
    test = get_object_or_404(AttestatsiyaTest, id=test_id, is_active=True, status='active')
    
    # Check if the user has already purchased the test (if it's not free)
    has_purchased = True
    if test.price > 0:
        has_purchased = AttestatsiyaPurchase.objects.filter(student=request.user, test=test).exists()

    context = {
        'test': test,
        'has_purchased': has_purchased,
    }
    return render(request, 'attestatsiya/test_detail.html', context)

@login_required
def take_test_view(request, test_id):
    test = get_object_or_404(AttestatsiyaTest, id=test_id, is_active=True, status='active')
    
    # Security check: Prevent taking a paid test without purchase
    if test.price > 0 and not AttestatsiyaPurchase.objects.filter(student=request.user, test=test).exists():
        messages.error(request, "Ushbu testni ishlash uchun avval uni sotib olishingiz kerak.")
        return redirect('attestatsiya:test_detail', test_id=test.id)

    if request.method == 'POST':
        questions = test.questions.all()
        total_questions = questions.count()
        correct_count = 0

        # Create the result record
        result = AttestatsiyaResult.objects.create(
            student=request.user,
            test=test,
            total_questions=total_questions
        )

        # Process each answer
        for q in questions:
            selected_ans_id = request.POST.get(f'question_{q.id}')
            is_correct = False
            selected_text = None

            if selected_ans_id:
                ans = AttestatsiyaAnswer.objects.filter(id=selected_ans_id).first()
                if ans:
                    selected_text = ans.text
                    if ans.is_correct:
                        is_correct = True
                        correct_count += 1
            
            # Save the student's specific choice for review
            AttestatsiyaStudentAnswer.objects.create(
                result=result,
                question=q,
                selected_option=selected_text,
                is_correct=is_correct
            )
        
        # Calculate final score and finish time
        result.correct_answers = correct_count
        result.percentage = (correct_count / total_questions * 100) if total_questions > 0 else 0
        result.completed_at = timezone.now()
        result.save()

        return redirect('attestatsiya:result_detail', result_id=result.id)

    # For GET request, load questions with their answers
    questions = test.questions.prefetch_related('answers').all()
    return render(request, 'attestatsiya/take_test.html', {'test': test, 'questions': questions})

@login_required
def result_detail_view(request, result_id):
    result = get_object_or_404(AttestatsiyaResult, id=result_id, student=request.user)
    student_answers = result.answers.select_related('question').all()
    
    # Try to get the lesson video if it exists
    lesson = getattr(result.test, 'lesson', None)

    context = {
        'result': result,
        'student_answers': student_answers,
        'lesson': lesson
    }
    return render(request, 'attestatsiya/result_detail.html', context)

from django.core.exceptions import PermissionDenied
from .forms import AttestatsiyaTestForm, AttestatsiyaQuestionForm, AnswerFormSet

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
            return redirect('attestatsiya:teacher_test_edit', test_id=test.id)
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
            return redirect('attestatsiya:teacher_test_edit', test_id=test.id)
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
            return redirect('attestatsiya:teacher_test_edit', test_id=test.id)
    else:
        q_form = AttestatsiyaQuestionForm()
        a_formset = AnswerFormSet()

    return render(request, 'teacher/question_form.html', {
        'q_form': q_form, 
        'a_formset': a_formset, 
        'test': test
    })

from django.db import transaction as db_transaction
from users.models import Wallet, Transaction as UserTransaction

@login_required
def purchase_test_view(request, test_id):
    if request.method == 'POST':
        test = get_object_or_404(AttestatsiyaTest, id=test_id, is_active=True, status='active')

        # Check if already purchased
        if AttestatsiyaPurchase.objects.filter(student=request.user, test=test).exists():
            messages.info(request, "Siz ushbu testni allaqachon xarid qilgansiz.")
            return redirect('attestatsiya:take_test', test_id=test.id)

        # Handle payment logic
        if test.price > 0:
            wallet, created = Wallet.objects.get_or_create(user=request.user)

            if wallet.balance < test.price:
                messages.error(request, "Hisobingizda mablag' yetarli emas. Iltimos, balansingizni to'ldiring.")
                return redirect('attestatsiya:test_detail', test_id=test.id)

            try:
                with db_transaction.atomic():
                    # 1. Deduct balance from student
                    wallet.balance -= test.price
                    wallet.save()

                    # 2. Record the transaction
                    UserTransaction.objects.create(
                        wallet=wallet,
                        sender=request.user,
                        amount=test.price,
                        transaction_type='purchase',
                        description=f"'{test.title}' testi xaridi"
                    )

                    # 3. Grant access to the test
                    AttestatsiyaPurchase.objects.create(
                        student=request.user,
                        test=test,
                        amount=test.price
                    )
            except Exception as e:
                messages.error(request, "To'lovni amalga oshirishda xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring.")
                return redirect('attestatsiya:test_detail', test_id=test.id)
        else:
            # Free test — grant access directly
            AttestatsiyaPurchase.objects.create(
                student=request.user,
                test=test,
                amount=0
            )

        messages.success(request, f"'{test.title}' muvaffaqiyatli xarid qilindi! Omad yor bo'lsin.")
        return redirect('attestatsiya:take_test', test_id=test.id)

    return redirect('attestatsiya:test_detail', test_id=test_id)

@login_required
def teacher_test_delete_view(request, test_id):
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    if request.method == 'POST':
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
        question.delete()
        messages.success(request, "Savol muvaffaqiyatli o'chirildi.")
        return redirect('attestatsiya:teacher_test_edit', test_id=test_id)

    return render(request, 'teacher/confirm_delete.html', {
        'object': question, 
        'title': 'Savolni o\'chirish',
        'cancel_url': reverse('attestatsiya:teacher_test_edit', kwargs={'test_id': test_id})
    })

from .models import AttestatsiyaLesson
from .forms import AttestatsiyaLessonForm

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
            return redirect('attestatsiya:teacher_test_edit', test_id=test.id)
    else:
        form = AttestatsiyaLessonForm()

    return render(request, 'teacher/lesson_form.html', {'form': form, 'test': test, 'title': "Dars qo'shish"})

@login_required
def teacher_test_results_view(request, test_id):
    # Ensure the test belongs to the logged-in teacher
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    # Fetch all results, ordered by highest percentage
    results = AttestatsiyaResult.objects.filter(test=test).select_related(
        'student'
    ).order_by('-percentage', '-completed_at')

    # Calculate basic statistics
    total_taken = results.count()
    avg_score = sum([r.percentage for r in results]) / total_taken if total_taken > 0 else 0

    return render(request, 'teacher/test_results.html', {
        'test': test,
        'results': results,
        'total_taken': total_taken,
        'avg_score': round(avg_score, 1)
    })
