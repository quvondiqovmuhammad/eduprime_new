import re
import uuid

from django.shortcuts import render, redirect, get_object_or_404, reverse
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.http import HttpResponse
from django.db import transaction
from django.db.models import Avg, Count
import json
from .models import Test, Question, Answer, TestResult, StudentAnswer, TestPurchase
from .decorators import teacher_required
from .utils_pdf import render_to_pdf
from users.models import CustomUser, Wallet, Transaction
from .utils import parse_word_with_gemini


@login_required
@teacher_required
def teacher_dashboard_view(request):
    # Fetch teacher's tests
    my_tests = Test.objects.filter(author=request.user).order_by('-created_at')

    context = {
        'my_tests': my_tests,
        'total_tests': my_tests.count(),
        'active_tests': my_tests.filter(status='active').count(),
    }
    return render(request, 'teacher/dashboard.html', context)


@login_required
@teacher_required
def teacher_profile_view(request):
    if request.method == 'POST':
        user = request.user
        if 'delete_avatar' in request.POST:
            if user.avatar:
                user.avatar.delete()
                messages.success(request, "Profil rasmi o'chirildi.")
            return redirect('lms:teacher_profile')
        if 'avatar' in request.FILES:
            if user.avatar:
                user.avatar.delete()
            user.avatar = request.FILES['avatar']
            user.save()
            messages.success(request, "Profil rasmi yangilandi.")
            return redirect('lms:teacher_profile')
        # Only update names, explicitly ignore 'subject' even if sent in POST
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.save()
        messages.success(request, "Profil ma'lumotlari muvaffaqiyatli yangilandi!")
        return redirect('lms:teacher_profile')

    context = {
        'subject_choices': CustomUser.SUBJECT_CHOICES,
    }
    return render(request, 'teacher/profile.html', context)


@login_required
@teacher_required
def teacher_wallet_view(request):
    return render(request, 'teacher/wallet.html')


@login_required
@teacher_required
def teacher_create_test_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        price = request.POST.get('price', 0)
        cover_image = request.FILES.get('cover_image')
        time_limit = request.POST.get('time_limit', 120)

        youtube_link = request.POST.get('youtube_link', '').strip()

        if title:
            new_test = Test.objects.create(
                author=request.user,
                title=title,
                description=description,
                price=price,
                cover_image=cover_image,
                youtube_link=youtube_link or None,
                time_limit=time_limit,
            )
            messages.success(request, "Yangi test muvaffaqiyatli yaratildi! Endi savollarni qo'shishingiz mumkin.")
            return redirect('lms:choose_method', test_id=new_test.id)

    return render(request, 'teacher/create_test.html')


@login_required
@teacher_required
def teacher_choose_method_view(request, test_id):
    test = get_object_or_404(Test, id=test_id, author=request.user)

    # Check if test already has questions. If yes, skip this page and go to grid.
    if Question.objects.filter(test=test).exists():
        return redirect('lms:add_questions', test_id=test.id)

    return render(request, 'teacher/choose_method.html', {'test': test})


@login_required
def developer_users_view(request):
    if request.user.user_type != 'superadmin' and not request.user.is_superuser:
        messages.error(request, "Bu sahifaga faqat Dasturchilar kira oladi.")
        return redirect('home')

    users = CustomUser.objects.all().order_by('-date_joined')

    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        new_role = request.POST.get('role')
        new_subject = request.POST.get('subject')

        try:
            target_user = CustomUser.objects.get(id=user_id)
            target_user.user_type = new_role

            if new_role == 'teacher':
                target_user.subject = new_subject
            else:
                target_user.subject = None

            target_user.save()
            messages.success(request, f"{target_user.email} roliga o'zgartirish kiritildi.")
        except CustomUser.DoesNotExist:
            messages.error(request, "Foydalanuvchi topilmadi.")

        return redirect('lms:developer_users')

    context = {
        'users': users,
        'subject_choices': CustomUser.SUBJECT_CHOICES,
    }
    return render(request, 'developer/users.html', context)


@login_required
@teacher_required
def teacher_add_questions_view(request, test_id):
    test = get_object_or_404(Test, id=test_id, author=request.user)
    q_order = request.GET.get('q')
    new_order = request.GET.get('new_order')
    editing_question = None

    if q_order and q_order.isdigit():
        editing_question = Question.objects.filter(test=test, order=int(q_order)).first()
    elif new_order is None and request.method == 'GET':
        # Only default to first question on GET if no new_order param (initial page load)
        first_question = test.questions.order_by('order').first()
        if first_question:
            editing_question = first_question

    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        ans_a = request.POST.get('ans_a')
        ans_b = request.POST.get('ans_b')
        ans_c = request.POST.get('ans_c')
        ans_d = request.POST.get('ans_d')
        correct_ans = request.POST.get('correct_ans')
        image = request.FILES.get('image')
        target_order = int(request.POST.get('target_order', 1))

        if question_text and ans_a and ans_b and ans_c and ans_d and correct_ans:
            if editing_question:
                # Update existing
                editing_question.text = question_text
                if image:
                    if editing_question.image:
                        editing_question.image.delete(save=False)
                    editing_question.image = image
                editing_question.save()

                # Delete old answers and create new ones with correct is_correct flag
                Answer.objects.filter(question=editing_question).delete()
                
                # Create answers with explicit is_correct flags
                ans_a_obj = Answer.objects.create(question=editing_question, text=ans_a, is_correct=(correct_ans == 'a'))
                ans_b_obj = Answer.objects.create(question=editing_question, text=ans_b, is_correct=(correct_ans == 'b'))
                ans_c_obj = Answer.objects.create(question=editing_question, text=ans_c, is_correct=(correct_ans == 'c'))
                ans_d_obj = Answer.objects.create(question=editing_question, text=ans_d, is_correct=(correct_ans == 'd'))
                
                # Debug logging - verify what was saved
                print(f"DEBUG: Updated Q{editing_question.order}, correct_ans={correct_ans}")
                print(f"DEBUG: Created answers - A:{ans_a_obj.is_correct}, B:{ans_b_obj.is_correct}, C:{ans_c_obj.is_correct}, D:{ans_d_obj.is_correct}")
                
                # Verify in database
                saved_answers = Answer.objects.filter(question=editing_question)
                for ans in saved_answers:
                    print(f"DEBUG: Verified in DB - Answer {ans.id}: text='{ans.text[:20]}', is_correct={ans.is_correct}")

                messages.success(request, f"{editing_question.order}-savol muvaffaqiyatli yangilandi!")
            else:
                # Create new question at the specific target_order
                question = Question.objects.create(test=test, text=question_text, image=image, order=target_order)
                Answer.objects.create(question=question, text=ans_a, is_correct=(correct_ans == 'a'))
                Answer.objects.create(question=question, text=ans_b, is_correct=(correct_ans == 'b'))
                Answer.objects.create(question=question, text=ans_c, is_correct=(correct_ans == 'c'))
                Answer.objects.create(question=question, text=ans_d, is_correct=(correct_ans == 'd'))

                messages.success(request, f"{target_order}-savol muvaffaqiyatli qo'shildi!")

            # STRICT REDIRECT LOGIC
            if request.POST.get('save_and_next') == 'true':
                if editing_question:
                    current_order = editing_question.order
                else:
                    current_order = target_order

                # Find the actual next question in the database
                next_question = test.questions.filter(order__gt=current_order).order_by('order').first()

                if next_question:
                    # Grid uses ?q= for existing questions — redirect to edit mode
                    return redirect(f"{reverse('lms:add_questions', args=[test.id])}?q={next_question.order}")
                else:
                    # No next question exists — check if there's an empty slot
                    if current_order < 50:
                        next_order = current_order + 1
                        return redirect(f"{reverse('lms:add_questions', args=[test.id])}?new_order={next_order}")
                    else:
                        return redirect('lms:teacher_dashboard')

            elif request.POST.get('save_and_exit') == 'true':
                messages.success(request, "Test saqlandi!")
                return redirect('lms:teacher_dashboard')
        else:
            messages.error(request, "Saqlashda xatolik: Barcha maydonlarni to'ldiring (savol matni, A, B, C, D variantlari va to'g'ri javob).")

    questions = Question.objects.filter(test=test).order_by('order', 'id')
    filled_orders = list(questions.values_list('order', flat=True))

    # Smart next_order calculation
    new_order_param = request.GET.get('new_order')
    if new_order_param and new_order_param.isdigit():
        next_order = int(new_order_param)
    else:
        existing_orders = set(filled_orders)
        next_order = 1
        while next_order in existing_orders and next_order <= 50:
            next_order += 1
        if next_order > 50:
            # All 50 slots filled — default to question 1 for review
            next_order = 1

    edit_data = None
    if editing_question:
        answers = list(Answer.objects.filter(question=editing_question).order_by('id'))
        edit_data = {
            'text': editing_question.text,
            'image': editing_question.image,
            'ans_a': answers[0].text if len(answers) > 0 else '',
            'ans_b': answers[1].text if len(answers) > 1 else '',
            'ans_c': answers[2].text if len(answers) > 2 else '',
            'ans_d': answers[3].text if len(answers) > 3 else '',
            'correct_ans': 'a' if len(answers)>0 and answers[0].is_correct else ('b' if len(answers)>1 and answers[1].is_correct else ('c' if len(answers)>2 and answers[2].is_correct else 'd')),
        }

    context = {
        'test': test,
        'filled_orders': filled_orders,
        'next_order': next_order,
        'editing_question': editing_question,
        'edit_data': edit_data,
    }
    return render(request, 'teacher/add_questions.html', context)


@login_required
@teacher_required
def teacher_edit_test_view(request, test_id):
    test = get_object_or_404(Test, id=test_id, author=request.user)

    if request.method == 'POST':
        test.title = request.POST.get('title', test.title)
        test.description = request.POST.get('description', test.description)
        test.price = request.POST.get('price', test.price)
        test.time_limit = request.POST.get('time_limit', 120)
        youtube_link = request.POST.get('youtube_link', '').strip()
        test.youtube_link = youtube_link or None
        test.status = request.POST.get('status', 'active')

        if 'cover_image' in request.FILES:
            if test.cover_image:
                test.cover_image.delete(save=False)
            test.cover_image = request.FILES['cover_image']

        test.save()
        messages.success(request, "Test ma'lumotlari yangilandi!")
        
        if 'save_and_exit' in request.POST:
            return redirect('lms:teacher_dashboard')
        else:
            return redirect('lms:add_questions', test_id=test.id)

    return render(request, 'teacher/edit_test.html', {'test': test})


@login_required
def student_dashboard_view(request):
    # Active tests for the student to take
    available_tests = Test.objects.filter(status='active').order_by('created_at')
    
    # Student's past results
    past_results = TestResult.objects.filter(student=request.user, completed_at__isnull=False).order_by('-completed_at')
    
    # Analytics Calculations
    total_tests = past_results.count()
    avg_score = past_results.aggregate(avg=Avg('percentage'))['avg'] or 0.0
    
    # Best Subject Calculation
    # Note: subject is stored on the CustomUser (author), so we group by test__author__subject
    subject_stats = past_results.values('test__author__subject').annotate(
        avg=Avg('percentage')
    ).order_by('-avg').first()
    
    if subject_stats and subject_stats['test__author__subject']:
        from users.models import CustomUser
        subject_choices = dict(CustomUser.SUBJECT_CHOICES)
        best_subject_name = subject_choices.get(subject_stats['test__author__subject'], subject_stats['test__author__subject'])
        best_subject_avg = subject_stats['avg']
    else:
        best_subject_name = None
        best_subject_avg = 0.0

    # Chart Data Calculation (Last 10 chronologically)
    last_10 = past_results[:10][::-1] # Get last 10 and reverse to oldest-to-newest
    chart_data = json.dumps([r.percentage for r in last_10])
    chart_labels = json.dumps([f"T{i+1}" for i in range(len(last_10))])
    
    context = {
        'available_tests': available_tests,
        'past_results': past_results,
        'total_tests': total_tests,
        'avg_score': avg_score,
        'best_subject_name': best_subject_name,
        'best_subject_avg': best_subject_avg,
        'chart_data': chart_data,
        'chart_labels': chart_labels,
    }
    return render(request, 'student/dashboard.html', context)


@login_required
def buy_test_view(request, test_id):
    test = get_object_or_404(Test, id=test_id, status='active')
    
    # If free or already bought, redirect directly to test
    if test.price <= 0 or TestPurchase.objects.filter(student=request.user, test=test).exists():
        return redirect('lms:take_test', test_id=test.id)
        
    if request.method == 'POST':
        with transaction.atomic():
            wallet = Wallet.objects.select_for_update().get(user=request.user)
            
            if wallet.balance >= test.price:
                # Deduct balance
                wallet.balance -= test.price
                wallet.save()
                
                # Log transaction
                Transaction.objects.create(
                    wallet=wallet,
                    sender=request.user,
                    amount=test.price,
                    transaction_type='purchase',
                    description=f"'{test.title}' testi xarid qilindi"
                )
                
                # Create purchase record
                TestPurchase.objects.create(
                    student=request.user,
                    test=test,
                    amount=test.price
                )
                
                messages.success(request, f"'{test.title}' muvaffaqiyatli xarid qilindi. Omad!")
                return redirect('lms:take_test', test_id=test.id)
            else:
                messages.error(request, "Hisobingizda yetarli mablag' yo'q. Iltimos, balansingizni to'ldiring.")
                return redirect('topup')
                
    context = {
        'test': test,
        'wallet': request.user.wallet
    }
    return render(request, 'student/buy_test.html', context)


@login_required
@never_cache
def student_take_test_view(request, test_id):
    test = get_object_or_404(Test, id=test_id, status='active')
        
    # Check if the test requires purchase and user hasn't bought it
    if test.price > 0 and not TestPurchase.objects.filter(student=request.user, test=test).exists():
        return redirect('lms:buy_test', test_id=test.id)
        
    questions = test.questions.all().order_by('order', 'id')
    
    context = {
        'test': test,
        'questions': questions,
        'total_questions': questions.count(),
    }
    return render(request, 'student/take_test.html', context)


@login_required
def student_test_result_view(request, result_id):
    result = get_object_or_404(TestResult, id=result_id, student=request.user)
    test = result.test
    
    # Fetch all questions for this test, ordered correctly
    questions = test.questions.all().order_by('order', 'id')
    
    # Create a dictionary of student answers for quick O(1) lookup
    student_answers = result.answers.all()
    student_answers_dict = {sa.question_id: sa for sa in student_answers}
    
    results_by_cat = {
        'fan': {'correct': 0, 'total': test.questions.filter(order__lte=35).count()},
        'kasbiy': {'correct': 0, 'total': test.questions.filter(order__gt=35, order__lte=40).count()},
        'pedagogik': {'correct': 0, 'total': test.questions.filter(order__gt=40).count()},
    }
    
    analysis_results = []
    score = 0
    
    for q in questions:
        sa = student_answers_dict.get(q.id)
        order = q.order
        
        # Determine category based on question order
        if order <= 35:
            cat = 'fan'
            category_name = "Mutaxassislik"
        elif order <= 40:
            cat = 'kasbiy'
            category_name = "Kasbiy standart"
        else:
            cat = 'pedagogik'
            category_name = "Pedagogik mahorat"
            
        is_correct = False
        selected_option = None
        q_score = 0
        
        if sa:
            is_correct = sa.is_correct
            if sa.selected_option and sa.selected_option.isdigit():
                selected_option = q.answers.filter(id=int(sa.selected_option)).first()
                
        if is_correct:
            results_by_cat[cat]['correct'] += 1
            q_score = 2
            score += q_score
            
        correct_option = q.answers.filter(is_correct=True).first()
        q.category_display = category_name 
        
        analysis_results.append({
            'question': q,
            'is_correct': is_correct,
            'score': q_score,
            'selected': selected_option,
            'correct_option': correct_option,
            'is_unanswered': sa is None,
        })
        
    # Calculate percentages for the CSS Bar Chart
    for cat in results_by_cat:
        tot = results_by_cat[cat]['total']
        cor = results_by_cat[cat]['correct']
        results_by_cat[cat]['percent'] = int((cor / tot) * 100) if tot > 0 else 0
    
    # Get subject name from author's choice
    subject_choices = dict(CustomUser.SUBJECT_CHOICES)
    subject_name = subject_choices.get(test.author.subject, test.author.subject)
    
    # Build YouTube embed URL
    embed_url = None
    if test.youtube_link:
        match = re.search(r'(?:v=|/)([0-9A-Za-z_-]{11}).*', test.youtube_link)
        if match:
            video_id = match.group(1)
            embed_url = f"https://www.youtube-nocookie.com/embed/{video_id}?controls=0&enablejsapi=1&origin=http://127.0.0.1:8000&rel=0"
    
    # Debug: print analysis results count
    print(f"DEBUG: Analysis results count: {len(analysis_results)}")
        
    context = {
        'test': test,
        'subject_name': subject_name,
        'result_id': result.id,
        'percentage': result.percentage,
        'score': score,
        'total_correct': result.correct_answers,
        'total_incorrect': result.total_questions - result.correct_answers,
        'total': result.total_questions,
        'results_by_cat': results_by_cat,
        'analysis_results': analysis_results,
        'embed_url': embed_url,
    }
    return render(request, 'student/result_detail.html', context)


@login_required
def student_submit_test_view(request, test_id):
    if request.method == 'POST':
        test = get_object_or_404(Test, id=test_id, status='active')
        questions = test.questions.all()
        total_q = questions.count()
        
        # Create Test Result
        result = TestResult.objects.create(
            student=request.user,
            test=test,
            total_questions=total_q,
        )
        
        correct_count = 0
        
        for question in questions:
            # Get the ID of the selected answer for this question
            selected_ans_id = request.POST.get(f'q_{question.id}')
            is_correct = False
            
            if selected_ans_id:
                try:
                    selected_ans = question.answers.get(id=selected_ans_id)
                    is_correct = selected_ans.is_correct
                    if is_correct:
                        correct_count += 1
                        
                    # Save the student's answer
                    StudentAnswer.objects.create(
                        result=result,
                        question=question,
                        selected_option=str(selected_ans.id),
                        is_correct=is_correct
                    )
                except:
                    pass
                    
        # Update final result
        result.correct_answers = correct_count
        result.percentage = round((correct_count / total_q) * 100, 1) if total_q > 0 else 0
        result.completed_at = timezone.now()
        result.save()
        
        messages.success(request, f"Test yakunlandi! Natijangiz: {result.percentage}%")
        return redirect('lms:test_result', result_id=result.id)
    
    return redirect('lms:student_dashboard')


@login_required
def download_certificate_view(request, result_id):
    result = get_object_or_404(TestResult, id=result_id, student=request.user)
    
    # Check if passed
    if result.percentage < 60:
        messages.error(request, "Sertifikat olish uchun kamida 60% natija ko'rsatishingiz kerak.")
        return redirect('lms:test_result', result_id=result.id)
        
    student_name = f"{result.student.first_name} {result.student.last_name}".strip()
    if not student_name:
        student_name = result.student.username
        
    unique_id = f"EP-{uuid.uuid4().hex[:6].upper()}"

    context = {
        'student_name': student_name.upper(),
        'test_title': result.test.title.upper(),
        'score': result.percentage,
        'date': result.completed_at.strftime("%d.%m.%Y"),
        'certificate_id': unique_id,
    }
    
    pdf = render_to_pdf('student/certificate_template.html', context)
    if pdf:
        response = HttpResponse(pdf, content_type='application/pdf')
        filename = f"Sertifikat_{result.student.username}_{result.test.id}.pdf"
        content = f"attachment; filename={filename}"
        response['Content-Disposition'] = content
        return response
        
    messages.error(request, "Sertifikat yaratishda xatolik yuz berdi.")
    return redirect('lms:test_result', result_id=result.id)


@login_required
@teacher_required
def teacher_delete_test_view(request, test_id):
    if request.method == 'POST':
        test = get_object_or_404(Test, id=test_id, author=request.user)
        test.delete()
        messages.success(request, "Test butunlay o'chirib yuborildi.")
    return redirect('lms:teacher_dashboard')


@login_required
@teacher_required
def teacher_upload_word_view(request, test_id):
    test = get_object_or_404(Test, id=test_id, author=request.user)

    if request.method == 'POST' and 'word_file' in request.FILES:
        word_file = request.FILES['word_file']

        # Call the AI utility
        parsed_data = parse_word_with_gemini(word_file)

        if parsed_data and isinstance(parsed_data, list):
            # Fill empty slots/append
            existing_orders = set(Question.objects.filter(test=test).values_list('order', flat=True))

            created_count = 0
            current_slot = 1

            for item in parsed_data:
                # Find the next empty slot
                while current_slot in existing_orders and current_slot <= 50:
                    current_slot += 1

                if current_slot > 50:
                    break

                try:
                    q = Question.objects.create(
                        test=test,
                        text=item.get('question', '...'),
                        order=current_slot
                    )
                    correct_key = str(item.get('correct', 'a')).lower()
                    Answer.objects.create(question=q, text=item.get('a', '-'), is_correct=(correct_key == 'a'))
                    Answer.objects.create(question=q, text=item.get('b', '-'), is_correct=(correct_key == 'b'))
                    Answer.objects.create(question=q, text=item.get('c', '-'), is_correct=(correct_key == 'c'))
                    Answer.objects.create(question=q, text=item.get('d', '-'), is_correct=(correct_key == 'd'))

                    existing_orders.add(current_slot)
                    created_count += 1
                except Exception as e:
                    print(f"Error at slot {current_slot}: {e}")

            if created_count > 0:
                messages.success(request, f"AI {created_count} ta savolni yukladi. Marhamat, tekshirib chiqing!")
                # REDIRECT TO QUESTION 1 EDIT MODE
                return redirect(f"{reverse('lms:add_questions', args=[test.id])}?q=1")
            else:
                messages.warning(request, "Hech qanday yangi savol qo'shilmadi.")
        else:
            messages.error(request, "AI tahlil qila olmadi. Iltimos API kalit o'rnatilganini va fayl formatini tekshiring.")

    return redirect('lms:add_questions', test_id=test.id)
