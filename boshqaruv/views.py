from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Sum, Q
from django.utils import timezone
from django.db import transaction as db_transaction
from decimal import Decimal
from django.urls import reverse
from datetime import datetime
from .decorators import admin_required, superuser_required, finance_access_required
from users.models import CustomUser, Wallet, Transaction, AdminProfile, SUBJECT_CHOICES

from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt
from .utils import get_user_profile_data

# Import test models with error handling
try:
    from dtm.models import DTMTest, DTMTestAttempt
except ImportError:
    DTMTest = None
    DTMTestAttempt = None

try:
    from ielts.models import IELTSTest, IELTSTestAttempt
except ImportError:
    IELTSTest = None
    IELTSTestAttempt = None

try:
    from sat.models import SATTest, SATTestAttempt
except ImportError:
    SATTest = None
    SATTestAttempt = None

try:
    from milliy.models import MilliyTest, MilliyTestAttempt
except ImportError:
    MilliyTest = None
    MilliyTestAttempt = None

try:
    from umumiy.models import UmumiyTest, UmumiyTestAttempt
except ImportError:
    UmumiyTest = None
    UmumiyTestAttempt = None


@login_required
@finance_access_required
def dashboard(request):
    """Admin dashboard - umumiy statistika"""
    if request.user.user_type == 'finance' and not request.user.is_superuser:
        return redirect('boshqaruv:finance_search')

    # Foydalanuvchilar statistikasi
    total_students = CustomUser.objects.filter(user_type='student').count()
    total_teachers = CustomUser.objects.filter(user_type='teacher').count()
    
    # Test statistikasi
    total_tests = AttestatsiyaTest.objects.count()
    if DTMTest:
        total_tests += DTMTest.objects.count()
    if IELTSTest:
        total_tests += IELTSTest.objects.count()
    if SATTest:
        total_tests += SATTest.objects.count()
    if MilliyTest:
        total_tests += MilliyTest.objects.count()
    if UmumiyTest:
        total_tests += UmumiyTest.objects.count()
    
    # Bugungi test topshirishlar
    total_attempts_today = AttestatsiyaTestAttempt.objects.filter(
        started_at__date=timezone.now().date()
    ).count()
    if DTMTestAttempt:
        total_attempts_today += DTMTestAttempt.objects.filter(
            started_at__date=timezone.now().date()
        ).count()
    if IELTSTestAttempt:
        total_attempts_today += IELTSTestAttempt.objects.filter(
            started_at__date=timezone.now().date()
        ).count()
    if SATTestAttempt:
        total_attempts_today += SATTestAttempt.objects.filter(
            started_at__date=timezone.now().date()
        ).count()
    if MilliyTestAttempt:
        total_attempts_today += MilliyTestAttempt.objects.filter(
            started_at__date=timezone.now().date()
        ).count()
    if UmumiyTestAttempt:
        total_attempts_today += UmumiyTestAttempt.objects.filter(
            started_at__date=timezone.now().date()
        ).count()
    
    # So'nggi tranzaksiyalar
    recent_transactions = Transaction.objects.select_related('wallet__user').order_by('-created_at')[:10]
    
    # Eng faol ustozlar
    top_teachers = CustomUser.objects.filter(
        user_type='teacher',
        authored_attestatsiya_tests__isnull=False
    ).annotate(
        test_count=Count('authored_attestatsiya_tests', distinct=True)
    ).order_by('-test_count')[:5]
    
    context = {
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_tests': total_tests,
        'total_attempts_today': total_attempts_today,
        'recent_transactions': recent_transactions,
        'top_teachers': top_teachers,
    }
    
    return render(request, 'boshqaruv/dashboard.html', context)


@login_required
@admin_required
def user_list(request):
    """Barcha foydalanuvchilar ro'yxati - admin va superuser uchun"""
    # Qidiruv
    search_query = request.GET.get('q', '')
    user_type_filter = request.GET.get('type', '')
    
    if user_type_filter == 'admin' and not request.user.is_superuser:
        messages.error(request, "Adminlarni ko'rish huquqingiz yo'q.")
        return redirect('boshqaruv:dashboard')
    
    users = CustomUser.objects.all().select_related('admin_profile', 'teacher_profile', 'student_profile')
    
    if not request.user.is_superuser:
        users = users.exclude(user_type='admin').exclude(is_superuser=True)
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    if user_type_filter:
        users = users.filter(user_type=user_type_filter)
        
    subject_filter = request.GET.get('subject', '')
    if user_type_filter == 'teacher' and subject_filter:
        users = users.filter(teacher_profile__subject=subject_filter)
    
    # Saralash
    sort_by = request.GET.get('sort', 'newest')
    if sort_by == 'oldest':
        users = users.order_by('date_joined')
    elif sort_by == 'name':
        users = users.order_by('last_name', 'first_name')
    else:  # newest
        users = users.order_by('-date_joined')
    
    # Pagination (20 tadan)
    from django.core.paginator import Paginator
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'user_type_filter': user_type_filter,
        'subject_filter': subject_filter,
        'sort_by': sort_by,
        'SUBJECT_CHOICES': SUBJECT_CHOICES,
    }
    
    return render(request, 'boshqaruv/user_list.html', context)


@login_required
@admin_required
def user_edit(request, user_id):
    """Foydalanuvchini tahrirlash"""
    target_user = get_object_or_404(CustomUser, id=user_id)
    
    # O'zini o'zgartirishga ruxsat
    if target_user == request.user:
        messages.error(request, "O'zingizning profilingni bu yerda tahrirlay olmaysiz.")
        return redirect('boshqaruv:user_list')
    
    if request.method == 'POST':
        # Foydalanuvchi ma'lumotlarini yangilash
        new_first_name = request.POST.get('first_name', target_user.first_name)
        new_last_name = request.POST.get('last_name', target_user.last_name)
        new_email = request.POST.get('email', target_user.email).strip()
        new_phone = request.POST.get('phone_number', target_user.phone_number)
        new_is_active = request.POST.get('is_active') == 'on'

        # Email uniqueness validation
        if new_email != target_user.email:
            if CustomUser.objects.filter(email=new_email).exclude(pk=target_user.pk).exists():
                messages.error(
                    request,
                    f"'{new_email}' email allaqachon boshqa foydalanuvchi tomonidan ishlatilmoqda."
                )
                context = {
                    'target_user': target_user,
                    'is_superuser': request.user.is_superuser,
                    'form_data': request.POST,
                }
                return render(request, 'boshqaruv/user_edit.html', context)

        target_user.first_name = new_first_name
        target_user.last_name = new_last_name
        target_user.email = new_email
        target_user.phone_number = new_phone
        target_user.is_active = new_is_active

        # Rolni o'zgartirish - faqat superuser admin/finance roliga o'tkazishi mumkin
        new_role = request.POST.get('user_type')

        if request.user.is_superuser:
            # Superuser istalgan rolni bera oladi (lekin is_superuser ni o'zgartira olmaydi)
            if new_role in ['student', 'teacher', 'admin', 'finance']:
                target_user.user_type = new_role
        else:
            # Oddiy admin faqat student/teacher/finance berishi mumkin
            allowed_roles = ['student', 'teacher', 'finance']
            if new_role in allowed_roles:
                target_user.user_type = new_role
            elif new_role in ['admin', 'superadmin']:
                messages.error(request, "Sizda bu rolni berish huquqi yo'q.")
                return redirect('boshqaruv:user_edit', user_id=target_user.id)

        target_user.save()

        # Admin profilini yangilash
        if target_user.user_type == 'admin':
            admin_profile, created = AdminProfile.objects.get_or_create(user=target_user)
            admin_profile.save()

        # Teacher single subject handling
        if target_user.user_type == 'teacher':
            selected_subject = request.POST.get('teacher_subject')
            if not selected_subject:
                messages.error(request, "Ustoz uchun fan tanlanishi shart!")
                return redirect('boshqaruv:user_edit', user_id=target_user.id)
                
            from users.models import TeacherProfile
            teacher_profile, created = TeacherProfile.objects.get_or_create(user=target_user)
            teacher_profile.subject = selected_subject
            teacher_profile.save()
            
        messages.success(request, f"{target_user.username} foydalanuvchisi muvaffaqiyatli yangilandi.")
        return redirect('boshqaruv:user_detail', user_id=target_user.id)
    
    current_subject = None
    if target_user.user_type == 'teacher' and hasattr(target_user, 'teacher_profile'):
        current_subject = target_user.teacher_profile.subject
        
    from users.models import SUBJECT_CHOICES
    
    context = {
        'target_user': target_user,
        'is_superuser': request.user.is_superuser,
        'subject_choices': SUBJECT_CHOICES,
        'current_subject': current_subject,
    }
    
    return render(request, 'boshqaruv/user_edit.html', context)


@login_required
@admin_required
def user_delete(request, user_id):
    """Foydalanuvchini o'chirish yoki nofaol qilish (qaram ma'lumotlariga qarab)"""
    target_user = get_object_or_404(CustomUser, id=user_id)
    
    if target_user == request.user:
        messages.error(request, "O'zingizni o'chira olmaysiz.")
        return redirect('boshqaruv:user_list')
        
    if not request.user.is_superuser and (target_user.is_superuser or target_user.user_type == 'admin'):
        messages.error(request, "Superadmin yoki boshqa Adminni o'chirish/nofaol qilish huquqingiz yo'q.")
        return redirect('boshqaruv:user_list')
        
    if target_user.is_superuser:
        messages.error(request, "Superadminni bu yerdan o'chirib bo'lmaydi.")
        return redirect('boshqaruv:user_list')
        
    # Check dependent records
    has_dependent = False
    dependent_reasons = []
    
    if Transaction.objects.filter(wallet__user=target_user).exists():
        has_dependent = True
        dependent_reasons.append("Hamyon tranzaksiyalari mavjud")
        
    if AttestatsiyaTestAttempt.objects.filter(student=target_user).exists() or AttestatsiyaTest.objects.filter(author=target_user).exists():
        has_dependent = True
        dependent_reasons.append("Attestatsiya testlari yoki urinishlari mavjud")
        
    if DTMTestAttempt and (DTMTestAttempt.objects.filter(student=target_user).exists() or DTMTest.objects.filter(author=target_user).exists()):
        has_dependent = True
        dependent_reasons.append("DTM testlari yoki urinishlari mavjud")
        
    if IELTSTestAttempt and (IELTSTestAttempt.objects.filter(student=target_user).exists() or IELTSTest.objects.filter(author=target_user).exists()):
        has_dependent = True
        dependent_reasons.append("IELTS testlari yoki urinishlari mavjud")
        
    if SATTestAttempt and (SATTestAttempt.objects.filter(student=target_user).exists() or SATTest.objects.filter(author=target_user).exists()):
        has_dependent = True
        dependent_reasons.append("SAT testlari yoki urinishlari mavjud")
        
    if MilliyTestAttempt and (MilliyTestAttempt.objects.filter(student=target_user).exists() or MilliyTest.objects.filter(author=target_user).exists()):
        has_dependent = True
        dependent_reasons.append("Milliy sertifikat testlari yoki urinishlari mavjud")
        
    if UmumiyTestAttempt and (UmumiyTestAttempt.objects.filter(student=target_user).exists() or UmumiyTest.objects.filter(author=target_user).exists()):
        has_dependent = True
        dependent_reasons.append("Umumiy testlar yoki urinishlar mavjud")
        
    if request.method == 'POST':
        if has_dependent:
            target_user.is_active = False
            target_user.save()
            messages.warning(request, f"{target_user.username} foydalanuvchisi o'chirilmadi, chunki uning qaram ma'lumotlari bor: {', '.join(dependent_reasons)}. Uning hisobi faqat nofaol holatga o'tkazildi.")
        else:
            username = target_user.username
            target_user.delete()
            messages.success(request, f"{username} foydalanuvchisi butunlay o'chirildi (qaram ma'lumotlari yo'q edi).")
        return redirect('boshqaruv:user_list')
        
    context = {
        'target_user': target_user,
        'has_dependent': has_dependent,
        'dependent_reasons': dependent_reasons,
    }
    return render(request, 'boshqaruv/user_confirm_delete.html', context)



@login_required
@admin_required
def teacher_permissions(request):
    """Eskirgan sahifa - foydalanuvchilar ro'yxatiga yo'naltiriladi"""
    return redirect('boshqaruv:user_list')


@login_required
@admin_required
def grant_permission(request):
    """Eskirgan endpoint"""
    return redirect('boshqaruv:user_list')


@login_required
@admin_required
def revoke_permission(request, permission_id):
    """Eskirgan endpoint"""
    return redirect('boshqaruv:user_list')


@login_required
@finance_access_required
def finance_overview(request):
    """Moliya statistikasi - barcha adminlar uchun"""
    # Filter parametrlari
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Barcha tranzaksiyalar
    transactions = Transaction.objects.select_related('wallet__user').all()
    
    # Sana bo'yicha filtrlash
    if date_from:
        transactions = transactions.filter(created_at__gte=date_from)
    
    if date_to:
        transactions = transactions.filter(created_at__lte=date_to + ' 23:59:59')
    
    # Saralash
    transactions = transactions.order_by('-created_at')
    
    # Pagination (50 tadan)
    from django.core.paginator import Paginator
    paginator = Paginator(transactions, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistika
    total_deposit = Transaction.objects.filter(transaction_type='deposit').aggregate(s=Sum('amount'))['s'] or 0
    total_withdrawal = Transaction.objects.filter(transaction_type='withdrawal').aggregate(s=Sum('amount'))['s'] or 0
    total_purchase = Transaction.objects.filter(transaction_type='purchase').aggregate(s=Sum('amount'))['s'] or 0
    
    context = {
        'page_obj': page_obj,
        'total_deposit': total_deposit,
        'total_withdrawal': total_withdrawal,
        'total_purchase': total_purchase,
        'transactions': page_obj,  # Template uchun
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'boshqaruv/finance.html', context)


@login_required
@admin_required
def admin_management(request):
    """Adminlarni boshqarish (faqat superuser)"""
    admins = CustomUser.objects.filter(
        user_type='admin'
    ).select_related('admin_profile').order_by('-date_joined')
    
    # Admin bo'lishi mumkin bo'lgan foydalanuvchilar (student, teacher)
    promotable_users = CustomUser.objects.filter(
        user_type__in=['student', 'teacher']
    ).order_by('username')
    
    context = {
        'admins': admins,
        'promotable_users': promotable_users,
    }
    
    return render(request, 'boshqaruv/admin_management.html', context)


@login_required
@superuser_required
def promote_to_admin(request, user_id):
    """Foydalanuvchini admin qilish (faqat superuser)"""
    if request.method != 'POST':
        return redirect('boshqaruv:admin_management')
    
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Faqat student yoki teacher ni admin qila olish
    if user.user_type not in ['student', 'teacher']:
        messages.error(request, "Faqat student yoki ustozni admin qila olasiz.")
        return redirect('boshqaruv:admin_management')
    
    # Admin qilish
    user.user_type = 'admin'
    user.save()
    
    # Admin profilini yaratish
    AdminProfile.objects.get_or_create(user=user)
    
    messages.success(request, f"{user.username} foydalanuvchisi admin qilindi.")
    return redirect('boshqaruv:admin_management')


@login_required
@superuser_required
def demote_admin(request, user_id):
    """Adminni student ga qaytarish (faqat superuser)"""
    if request.method != 'POST':
        return redirect('boshqaruv:admin_management')
    
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Faqat admin ni student ga qaytarish
    if user.user_type != 'admin':
        messages.error(request, "Faqat adminni student ga qaytara olasiz.")
        return redirect('boshqaruv:admin_management')
    
    # Superadmin ni tushirib bo'lmaydi
    if user.is_superuser:
        messages.error(request, "Superadmin ni tushirib bo'lmaydi.")
        return redirect('boshqaruv:admin_management')
    
    # Student ga qaytarish
    user.user_type = 'student'
    user.save()
    
    # Admin profilini o'chirish
    AdminProfile.objects.filter(user=user).delete()
    
    messages.success(request, f"{user.username} foydalanuvchisi student ga qaytarildi.")
    return redirect('boshqaruv:admin_management')


@login_required
@admin_required
def purchases_view(request):
    """Xaridlar ro'yxati - Transaction type='purchase'"""
    search_query = request.GET.get('q', '')
    
    purchases = Transaction.objects.filter(
        transaction_type='purchase'
    ).select_related('wallet__user').order_by('-created_at')
    
    if search_query:
        purchases = purchases.filter(
            Q(wallet__user__username__icontains=search_query) |
            Q(wallet__user__first_name__icontains=search_query) |
            Q(wallet__user__last_name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Pagination (50 tadan)
    from django.core.paginator import Paginator
    paginator = Paginator(purchases, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'boshqaruv/purchases.html', context)


@login_required
@admin_required
def attempts_view(request):
    """Test topshirish urinishlari ro'yxati"""
    search_query = request.GET.get('q', '')
    test_filter = request.GET.get('test', '')
    
    # Hozircha faqat attestatsiya testlari
    attempts = AttestatsiyaTestAttempt.objects.filter(
        completed_at__isnull=False
    ).select_related('student', 'test', 'result').order_by('-completed_at')
    
    # TODO: boshqa test turlari (DTM, IELTS, SAT, Milliy) tugagandanda shu yerga qo'shiladi
    
    if search_query:
        attempts = attempts.filter(
            Q(student__username__icontains=search_query) |
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(test__title__icontains=search_query)
        )
    
    if test_filter:
        attempts = attempts.filter(test_id=test_filter)
    
    # Pagination (50 tadan)
    from django.core.paginator import Paginator
    paginator = Paginator(attempts, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Testlar ro'yxati (filter uchun)
    tests = AttestatsiyaTest.objects.all().order_by('title')
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'test_filter': test_filter,
        'tests': tests,
    }
    
    return render(request, 'boshqaruv/attempts.html', context)


@login_required
@admin_required
def test_leaderboard_view(request, test_id):
    """Test bo'yicha reyting (top 50)"""
    test = get_object_or_404(AttestatsiyaTest, id=test_id)
    
    leaderboard = AttestatsiyaTestAttempt.objects.filter(
        test=test,
        completed_at__isnull=False
    ).select_related('student', 'result').order_by('-score', 'completed_at')[:50]
    
    context = {
        'test': test,
        'leaderboard': leaderboard,
    }
    
    return render(request, 'boshqaruv/leaderboard.html', context)


@login_required
@finance_access_required
def finance_search_view(request):
    """GET ?unique_id=12345678 -> shows the target user's card with balance and the correct action form."""
    target_user = None
    query = request.GET.get('unique_id', '').strip()
    
    if query:
        target_user = CustomUser.objects.filter(unique_id=query).select_related('wallet').first()
        if not target_user:
            messages.error(request, "Bunday ID raqamli foydalanuvchi topilmadi.")
            
    return render(request, 'boshqaruv/finance_search.html', {'target_user': target_user, 'query': query})

@login_required
@finance_access_required
def finance_deposit_view(request, user_id):
    if request.user.user_type == 'admin' and not request.user.is_superuser:
        messages.error(request, "Admin roliga moliya operatsiyalari taqiqlangan.")
        return redirect('boshqaruv:finance_search')
        
    if request.method != 'POST':
        return redirect('boshqaruv:finance_search')
        
    target_user = get_object_or_404(CustomUser, id=user_id)
    if target_user.user_type != 'student':
        messages.error(request, "Faqat o'quvchilarga pul kirgizish mumkin.")
        return redirect(f"{reverse('boshqaruv:finance_search')}?unique_id={target_user.unique_id}")
        
    amount_raw = request.POST.get('amount', '')
    try:
        amount = Decimal(amount_raw)
        if amount <= 0:
            raise ValueError
    except (ValueError, TypeError, Exception):
        messages.error(request, "Noto'g'ri summa kiritildi.")
        return redirect(f"{reverse('boshqaruv:finance_search')}?unique_id={target_user.unique_id}")
        
    description = request.POST.get('description', '').strip() or f"{request.user.username} tomonidan kirgizildi"
    
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get(user=target_user)
        wallet.balance += amount
        wallet.save()
        
        Transaction.objects.create(
            wallet=wallet,
            sender=request.user,
            amount=amount,
            transaction_type='deposit',
            description=description,
        )
        
    messages.success(request, f"{target_user.username} hisobiga {amount} UZS kirgizildi.")
    return redirect(f"{reverse('boshqaruv:finance_search')}?unique_id={target_user.unique_id}")


@login_required
@finance_access_required
def finance_withdraw_view(request, user_id):
    if request.user.user_type == 'admin' and not request.user.is_superuser:
        messages.error(request, "Admin roliga moliya operatsiyalari taqiqlangan.")
        return redirect('boshqaruv:finance_search')
        
    if request.method != 'POST':
        return redirect('boshqaruv:finance_search')
        
    target_user = get_object_or_404(CustomUser, id=user_id)
    if target_user.user_type != 'teacher':
        messages.error(request, "Faqat ustozlardan pul chiqarish mumkin.")
        return redirect(f"{reverse('boshqaruv:finance_search')}?unique_id={target_user.unique_id}")
        
    amount_raw = request.POST.get('amount', '')
    try:
        amount = Decimal(amount_raw)
        if amount <= 0:
            raise ValueError
    except (ValueError, TypeError, Exception):
        messages.error(request, "Noto'g'ri summa kiritildi.")
        return redirect(f"{reverse('boshqaruv:finance_search')}?unique_id={target_user.unique_id}")
        
    description = request.POST.get('description', '').strip() or f"{request.user.username} tomonidan chiqarildi"
    
    with db_transaction.atomic():
        wallet = Wallet.objects.select_for_update().get(user=target_user)
        if wallet.balance < amount:
            messages.error(request, "Hisobda yetarli mablag' yo'q.")
            return redirect(f"{reverse('boshqaruv:finance_search')}?unique_id={target_user.unique_id}")
            
        wallet.balance -= amount
        wallet.save()
        
        Transaction.objects.create(
            wallet=wallet,
            sender=request.user,
            amount=amount,
            transaction_type='withdrawal',
            description=description,
        )
        
    messages.success(request, f"{target_user.username} hisobidan {amount} UZS chiqarildi.")
    return redirect(f"{reverse('boshqaruv:finance_search')}?unique_id={target_user.unique_id}")


APP_LABELS = {
    'attestatsiya': 'Attestatsiya',
    'dtm': 'DTM',
    'ielts': 'IELTS',
    'sat': 'SAT',
    'milliy': 'Milliy',
    'core': 'Umumiy',
}

@login_required
@admin_required
def user_detail(request, user_id):
    """Foydalanuvchining to'liq profili (admin/superadmin uchun)"""
    target_user = get_object_or_404(CustomUser, id=user_id)
    
    context = {
        'target_user': target_user,
    }
    
    if target_user.user_type == 'teacher':
        test_ruxsatlari = []
        from users.models import ExamPermission
        granted_perms = ExamPermission.objects.filter(teacher=target_user).values_list('exam_type', flat=True)
        for code, name in APP_LABELS.items():
            if code in granted_perms:
                test_ruxsatlari.append({'code': code, 'name': name, 'status': 'qualified'})
        context['test_ruxsatlari'] = test_ruxsatlari
    
    context.update(get_user_profile_data(target_user))

        
    return render(request, 'boshqaruv/user_detail.html', context)


@login_required
@admin_required
def exam_analytics(request, exam_type):
    """Specific exam analytics page"""
    from django.http import Http404
    
    if exam_type not in APP_LABELS:
        raise Http404("Bunday fan mavjud emas")
        
    title = APP_LABELS[exam_type]
    
    # Teachers list has been moved to its own dedicated view (exam_teachers)
    # 2 & 3. Stats and Attempts
    test_count = 0
    attempts_count = 0
    
    try:
        if exam_type == 'attestatsiya':
            from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt
            test_count = AttestatsiyaTest.objects.count()
            attempts_count = AttestatsiyaTestAttempt.objects.filter(is_submitted=True).count()
        elif exam_type == 'dtm':
            from dtm.models import DTMExam
            test_count = DTMExam.objects.count()
        elif exam_type == 'ielts':
            from ielts.models import IELTSExam
            test_count = IELTSExam.objects.count()
    except Exception as e:
        # Ignore import/model errors for apps that don't have models yet
        pass
        
    context = {
        'exam_type': exam_type,
        'title': title,
        'title': title,
        'test_count': test_count,
        'attempts_count': attempts_count,
    }
    return render(request, 'boshqaruv/exam_analytics.html', context)


@login_required
@admin_required
def exam_teachers(request, exam_type):
    """Specific exam teachers dedicated page"""
    from django.http import Http404
    
    if exam_type not in APP_LABELS:
        raise Http404("Bunday fan mavjud emas")
        
    title = f"{APP_LABELS[exam_type]} - Ustozlar"
    
    from users.models import ExamPermission
    
    teachers = CustomUser.objects.filter(
        user_type='teacher',
        exam_permissions__exam_type=exam_type
    )
        
    attached_ids = teachers.values_list('id', flat=True)
    unassigned_teachers = CustomUser.objects.filter(
        user_type='teacher',
        teacher_profile__subject__isnull=False
    ).exclude(teacher_profile__subject='').exclude(id__in=attached_ids)
    
    # Apply eligibility filtering based on exam_type mapping rules
    if exam_type == 'ielts':
        unassigned_teachers = unassigned_teachers.filter(teacher_profile__subject='Ingliz tili')
    elif exam_type == 'sat':
        # Future note: To assemble a single SAT test using questions from both subjects, 
        # a separate larger feature will be needed. This rule just dictates attachment eligibility.
        unassigned_teachers = unassigned_teachers.filter(teacher_profile__subject__in=['Matematika', 'Ingliz tili'])
    
    unassigned_teachers = unassigned_teachers.distinct()
    
    from users.models import SUBJECT_CHOICES
        
    context = {
        'exam_type': exam_type,
        'title': title,
        'teachers': teachers.distinct(),
        'unassigned_teachers': unassigned_teachers,
        'SUBJECT_CHOICES': SUBJECT_CHOICES,
    }
    return render(request, 'boshqaruv/exam_teachers.html', context)


@login_required
@admin_required
def attach_exam_teacher(request, exam_type):
    """Assign a subject to an unassigned teacher to attach them"""
    from users.models import CustomUser, ExamPermission
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        if user_id:
            teacher = get_object_or_404(CustomUser, id=user_id, user_type='teacher')
            profile = getattr(teacher, 'teacher_profile', None)
            subject = profile.subject if profile else ''
            
            if subject:
                # Validate eligibility against rules
                is_eligible = True
                if exam_type == 'ielts' and subject != 'Ingliz tili':
                    is_eligible = False
                elif exam_type == 'sat' and subject not in ['Matematika', 'Ingliz tili']:
                    is_eligible = False
                    
                if not is_eligible:
                    messages.error(request, f"Ushbu ustozning fani ({subject}) {exam_type.upper()} testiga biriktirishga mos kelmaydi.")
                else:
                    ExamPermission.objects.get_or_create(teacher=teacher, exam_type=exam_type)
                    messages.success(request, f"{teacher.get_full_name() or teacher.username} ({subject}) ushbu test turiga muvaffaqiyatli biriktirildi.")
            else:
                messages.error(request, "Tanlangan ustozning fani tizimda belgilanmaganligi sababli biriktirib bo'lmadi. Avval ustoz profiliga kirib fan belgilang.")
        else:
            messages.error(request, "Ustoz tanlanmagan.")
            
    return redirect('boshqaruv:exam_teachers', exam_type=exam_type)

@login_required
@admin_required
def remove_exam_teacher(request, exam_type, user_id):
    """Remove explicitly attached teacher from exam type"""
    from users.models import CustomUser, ExamPermission
    if request.method == 'POST':
        teacher = get_object_or_404(CustomUser, id=user_id, user_type='teacher')
        deleted, _ = ExamPermission.objects.filter(teacher=teacher, exam_type=exam_type).delete()
        if deleted:
            messages.success(request, f"{teacher.get_full_name() or teacher.username} ushbu test turidan olib tashlandi.")
    return redirect('boshqaruv:exam_teachers', exam_type=exam_type)


@login_required
@admin_required
def exam_chart_data(request, exam_type):
    from django.http import JsonResponse
    from django.db.models import Count
    from django.db.models.functions import TruncDate
    
    data = {'labels': [], 'counts': []}
    
    try:
        if exam_type == 'attestatsiya':
            from attestatsiya.models import AttestatsiyaTestAttempt
            
            attempts = AttestatsiyaTestAttempt.objects.filter(is_submitted=True).annotate(
                date=TruncDate('started_at')
            ).values('date').annotate(count=Count('id')).order_by('date')
            
            for item in attempts:
                if item['date']:
                    data['labels'].append(item['date'].strftime('%Y-%m-%d'))
                    data['counts'].append(item['count'])
    except Exception:
        pass
                
    return JsonResponse(data)
