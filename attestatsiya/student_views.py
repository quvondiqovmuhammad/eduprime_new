from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils import timezone
import json

from core.models import TeacherSubjectPermission
from .models import AttestatsiyaTest, AttestatsiyaQuestion, AttestatsiyaAnswer, AttestatsiyaTestAttempt, AttestatsiyaStudentAnswer, AttestatsiyaTestResult, AttestatsiyaLesson, create_attestatsiya_test_result


@login_required
def available_tests_view(request):
    """Mavjud attestatsiya testlar ro'yxati"""
    if request.user.user_type != 'student':
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q.")
        return redirect('users:login')
    
    # Barcha aktiv testlarni olish
    tests = AttestatsiyaTest.objects.filter(status='active').select_related('author')
    
    # Qidiruv (title bo'yicha)
    search_query = request.GET.get('q', '')
    if search_query:
        tests = tests.filter(title__icontains=search_query)
    
    # Fan bo'yicha filter
    subject_filter = request.GET.get('subject', '')
    if subject_filter:
        tests = tests.filter(subject_name=subject_filter)
    
    # Narx bo'yicha saralash
    sort_by = request.GET.get('sort', 'newest')
    if sort_by == 'price_asc':
        tests = tests.order_by('price')
    elif sort_by == 'price_desc':
        tests = tests.order_by('-price')
    elif sort_by == 'oldest':
        tests = tests.order_by('created_at')
    else:  # newest
        tests = tests.order_by('-created_at')
    
    # Pagination (12 tadan sahifada)
    paginator = Paginator(tests, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Har bir test uchun foydalanuvchi holatini tekshirish
    test_data = []
    for test in page_obj:
        # Sotib olganmi?
        has_purchased = hasattr(request.user, 'wallet') and \
                       request.user.wallet.transactions.filter(
                           transaction_type='purchase',
                           description__contains=test.title
                       ).exists()
        
        # Topshirganmi?
        has_attempted = AttestatsiyaTestAttempt.objects.filter(
            student=request.user,
            test=test,
            is_submitted=True
        ).exists()
        
        test_data.append({
            'test': test,
            'has_purchased': has_purchased,
            'has_attempted': has_attempted
        })
    
    context = {
        'page_obj': page_obj,
        'test_data': test_data,
        'search_query': search_query,
        'subject_filter': subject_filter,
        'sort_by': sort_by,
        'subjects': AttestatsiyaTest.objects.values_list('subject_name', flat=True).distinct(),
    }
    
    return render(request, 'attestatsiya/available_tests.html', context)


@login_required
def test_purchase_view(request, test_id):
    """Testni sotib olish"""
    if request.user.user_type != 'student':
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q.")
        return redirect('users:login')
    
    test = get_object_or_404(AttestatsiyaTest, id=test_id, status='active')
    
    # Avval tugallangan attemptni qidirish
    existing_attempt = AttestatsiyaTestAttempt.objects.filter(
        student=request.user,
        test=test,
        is_submitted=True,
        completed_at__isnull=False
    ).first()
    if existing_attempt:
        messages.info(request, "Siz bu testni allaqachon topshirgansiz. Natijangizni ko'rish uchun pastga boring.")
        return redirect('attestatsiya:student:test_result', attempt_id=existing_attempt.id)
    
    # Faol (tugallanmagan) attemptni qidirish (agar oldin to'lab, testni yopib qo'ygan bo'lsa)
    in_progress = AttestatsiyaTestAttempt.objects.filter(
        student=request.user, 
        test=test, 
        is_submitted=False
    ).first()
    if in_progress:
        return redirect('attestatsiya:student:take_test', test_id=test.id)
    
    # Bepul test bo'lsa, attempt yaratish va yo'naltirish
    if test.price == 0:
        AttestatsiyaTestAttempt.objects.create(
            student=request.user,
            test=test,
            is_submitted=False,
            started_at=timezone.now()
        )
        messages.success(request, "Bu test bepul! Testni boshlashingiz mumkin.")
        return redirect('attestatsiya:student:take_test', test_id=test.id)
    
    # Wallet mavjudligini tekshirish
    if not hasattr(request.user, 'wallet'):
        messages.error(request, "Sizning hamyoningiz topilmadi. Iltimos, admin bilan bog'laning.")
        return redirect('attestatsiya:student:available_tests')
    
    # Balansni tekshirish
    if request.user.wallet.balance < test.price:
        messages.error(
            request,
            f"Sizning balansingiz yetarli emas. Test narxi: {test.price} UZS. "
            f"Iltimos, hisobni to'ldiring."
        )
        return redirect('attestatsiya:student:available_tests')
    
    # Transaction yaratish (race condition oldini olish uchun atomic)
    try:
        with transaction.atomic():
            # Wallet ni qulflash (select_for_update)
            from users.models import Wallet
            wallet = Wallet.objects.select_for_update().get(user=request.user)
            
            # Balansni qayta tekshirish (concurrent transactionlar uchun)
            if wallet.balance < test.price:
                messages.error(
                    request,
                    f"Sizning balansingiz yetarli emas. Test narxi: {test.price} UZS."
                )
                return redirect('attestatsiya:student:available_tests')
            
            # Balansni kamaytirish
            wallet.balance -= test.price
            wallet.save()
            
            # Transaction yaratish
            from users.models import Transaction
            Transaction.objects.create(
                wallet=wallet,
                sender=request.user,
                amount=test.price,
                transaction_type='purchase',
                description=f"Attestatsiya test sotib olindi: {test.title}"
            )
            
            # Attempt yaratish (faqat to'lov muvaffaqiyatli bo'lgandan keyin)
            AttestatsiyaTestAttempt.objects.create(
                student=request.user,
                test=test,
                is_submitted=False,
                started_at=timezone.now()
            )
            
            messages.success(
                request,
                f"Test muvaffaqiyatli sotib olindi! Endi testni topshirishingiz mumkin."
            )
            return redirect('attestatsiya:student:take_test', test_id=test.id)
    
    except Exception as e:
        messages.error(request, f"Xatolik yuz berdi: {str(e)}")
        return redirect('attestatsiya:student:available_tests')


@login_required
def take_test_view(request, test_id):
    """Testni topshirish"""
    if request.user.user_type != 'student':
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q.")
        return redirect('users:login')
    
    test = get_object_or_404(AttestatsiyaTest, id=test_id, status='active')
    
    # Avval tugallangan attemptni qidirish
    existing_attempt = AttestatsiyaTestAttempt.objects.filter(
        student=request.user,
        test=test,
        is_submitted=True,
        completed_at__isnull=False
    ).first()
    
    if existing_attempt:
        messages.info(request, "Siz bu testni allaqachon topshirgansiz. Natijangizni ko'rish uchun pastga boring.")
        return redirect('attestatsiya:student:test_result', attempt_id=existing_attempt.id)
    
    # Faol attemptni qidirish (bu faqat test_purchase_view da yaratiladi)
    attempt = AttestatsiyaTestAttempt.objects.filter(
        student=request.user,
        test=test,
        is_submitted=False
    ).first()
    
    if not attempt:
        messages.warning(request, "Siz bu testni hali boshlamagansiz yoki to'lov qilinmagan.")
        return redirect('attestatsiya:student:available_tests')
    
    # Barcha savollarni va javoblarni olish
    questions = test.questions.all().prefetch_related('answers')
    
    # Deadline hisoblash
    deadline = attempt.started_at + timezone.timedelta(minutes=test.time_limit)
    
    # Timer ma'lumotini JSON qilib tayyorlash
    timer_data = {
        'started_at': attempt.started_at.isoformat(),
        'duration_minutes': test.time_limit,
        'deadline': deadline.isoformat(),
        'now': timezone.now().isoformat(),
    }
    
    context = {
        'test': test,
        'attempt': attempt,
        'questions': questions,
        'timer_data': json.dumps(timer_data),
        'total_questions': questions.count(),
    }
    
    return render(request, 'attestatsiya/take_test.html', context)


@login_required
def submit_test_view(request):
    """Test natijasini yuborish"""
    if request.user.user_type != 'student':
        return JsonResponse({'error': 'Ruxsat yo\'q'}, status=403)
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Faqat POST so\'rovlar qabul qilinadi'}, status=405)
    
    try:
        data = json.loads(request.body)
        test_id = data.get('test_id')
        answers = data.get('answers', {})  # {question_id: answer_id}
        
        test = get_object_or_404(AttestatsiyaTest, id=test_id, status='active')
        
        # TestAttempt ni olish (yangi yaratmaymiz, chunki take_test_view da yaratilgan bo'lishi kerak)
        attempt = AttestatsiyaTestAttempt.objects.filter(
            student=request.user,
            test=test,
            is_submitted=False
        ).first()
        
        if not attempt:
            return JsonResponse({'error': 'Aktiv test topilmadi'}, status=404)
        
        # Agar test allaqachon topshirilgan bo'lsa
        if attempt.is_submitted:
            return JsonResponse({'error': 'Test allaqachon topshirilgan'}, status=400)
        
        # Deadline tekshiruvi (10 soniya grace period bilan)
        deadline = attempt.started_at + timezone.timedelta(minutes=test.time_limit)
        is_late = timezone.now() > deadline
        is_expired = timezone.now() > (deadline + timezone.timedelta(seconds=10))
        
        # Barcha savollarni olish
        all_questions = test.questions.all()
        question_dict = {str(q.id): q for q in all_questions}
        
        # Javoblarni saqlash va tekshirish
        with transaction.atomic():
            if not is_expired:
                for question_id_str, answer_id in answers.items():
                    question_id = int(question_id_str)
                    question = question_dict.get(str(question_id))
                    
                    if not question:
                        continue
                    
                    # Javobni olish
                    selected_answer = AttestatsiyaAnswer.objects.filter(id=answer_id, question=question).first()
                    
                    # To'g'ri javobni aniqlash (server tomonda!)
                    correct_answer = question.answers.filter(is_correct=True).first()
                    is_correct = selected_answer and selected_answer.id == correct_answer.id if correct_answer else False
                    
                    # StudentAnswer yaratish yoki yangilash
                    AttestatsiyaStudentAnswer.objects.update_or_create(
                        attempt=attempt,
                        question=question,
                        defaults={
                            'selected_answer': selected_answer,
                            'is_correct': is_correct
                        }
                    )
            
            # TestAttempt ni yakunlash
            attempt.completed_at = timezone.now()
            attempt.is_submitted = True
            attempt.is_late = is_late
            attempt.save(update_fields=['completed_at', 'is_submitted', 'is_late'])
            
            # TestResult yaratish
            result = create_attestatsiya_test_result(attempt)
        
        return JsonResponse({
            'success': True,
            'redirect_url': f'/attestatsiya/student/test-result/{attempt.id}/',
            'is_late': is_late,
            'percentage': result.percentage
        })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def test_result_view(request, attempt_id):
    """Test natijasini ko'rsatish"""
    attempt = get_object_or_404(AttestatsiyaTestAttempt, id=attempt_id)
    
    # Ruxsat tekshiruvi: o'zi, test muallifi, admin, yoki attestatsiya o'qituvchisi
    is_owner = attempt.student == request.user
    is_author = attempt.test.author == request.user
    is_admin = request.user.user_type == 'admin' or request.user.is_superuser
    has_permission = TeacherSubjectPermission.objects.filter(
        teacher=request.user, app_label='attestatsiya'
    ).exists()
    
    if not (is_owner or is_author or is_admin or has_permission):
        messages.error(request, "Sizda bu natijani ko'rish huquqi yo'q.")
        return redirect('attestatsiya:student:available_tests')
    
    # Agar test hali topshirilmagan bo'lsa
    if not attempt.is_submitted or not attempt.completed_at:
        messages.warning(request, "Bu test hali topshirilmagan.")
        return redirect('attestatsiya:student:take_test', test_id=attempt.test.id)
    
    # TestResult ni yaratish (agar mavjud bo'lmasa)
    result = create_attestatsiya_test_result(attempt)
    
    # Dars videosini olish (agar mavjud bo'lsa)
    lesson = getattr(attempt.test, 'lesson', None)
    
    # Barcha javoblarni olish
    student_answers = attempt.student_answers.select_related('question', 'selected_answer').all().order_by('question__order')
    
    # Har bir savol uchun to'g'ri javob va YouTube link
    questions_with_answers = []
    for sa in student_answers:
        correct_answer = sa.question.answers.filter(is_correct=True).first()
        questions_with_answers.append({
            'question': sa.question,
            'selected_answer': sa.selected_answer,
            'correct_answer': correct_answer,
            'is_correct': sa.is_correct,
        })
    
    context = {
        'attempt': attempt,
        'result': result,
        'questions_with_answers': questions_with_answers,
        'test': attempt.test,
        'lesson': lesson,
    }
    
    return render(request, 'attestatsiya/test_result.html', context)


@login_required
def student_history_view(request):
    """O'quvchining testlar tarixi"""
    if request.user.user_type != 'student':
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q.")
        return redirect('users:login')
    
    # Faqat topshirilgan testlar
    attempts = AttestatsiyaTestAttempt.objects.filter(
        student=request.user,
        is_submitted=True,
        completed_at__isnull=False
    ).select_related('test').order_by('-completed_at')
    
    # Pagination (10 tadan sahifada)
    paginator = Paginator(attempts, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # O'rtacha foizni hisoblash
    total_percentage = 0
    count_with_result = 0
    for attempt in page_obj:
        if hasattr(attempt, 'result') and attempt.result:
            total_percentage += attempt.result.percentage
            count_with_result += 1
    
    average_percentage = (total_percentage / count_with_result) if count_with_result > 0 else 0
    
    context = {
        'page_obj': page_obj,
        'average_percentage': round(average_percentage, 1),
    }
    
    return render(request, 'attestatsiya/student_history.html', context)


@login_required
def student_lesson_view(request, test_id):
    """O'quvchi uchun dars videosini ko'rish"""
    if request.user.user_type != 'student':
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q.")
        return redirect('users:login')
    
    test = get_object_or_404(AttestatsiyaTest, id=test_id, status='active')
    
    # Tekshirish: student testni sotib olganmi yoki bepulmi
    has_purchased = hasattr(request.user, 'wallet') and \
                   request.user.wallet.transactions.filter(
                       transaction_type='purchase',
                       description__contains=test.title
                   ).exists()
    
    if not (has_purchased or test.price == 0):
        messages.error(request, "Bu testni sotib olishishingiz kerak.")
        return redirect('attestatsiya:student:available_tests')
    
    # Dars videosini olish
    try:
        lesson = test.lesson
    except AttestatsiyaLesson.DoesNotExist:
        messages.info(request, "Bu test uchun hali dars videosi qo'shilmagan.")
        return redirect('attestatsiya:student:available_tests')
    
    context = {
        'test': test,
        'lesson': lesson,
    }
    
    return render(request, 'attestatsiya/student_lesson.html', context)
