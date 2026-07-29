from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Sum, Q
from django.utils import timezone
from django.db import transaction as db_transaction
from decimal import Decimal
from django.urls import reverse
from datetime import datetime, timedelta

from .decorators import admin_required, superuser_required, finance_access_required
from users.models import CustomUser, Wallet, Transaction, AdminProfile, TeacherProfile
from core.models import TeacherSubjectPermission
from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt, AttestatsiyaTestResult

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
    
    users = CustomUser.objects.all().select_related('admin_profile', 'teacher_profile', 'student_profile')
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    if user_type_filter:
        users = users.filter(user_type=user_type_filter)
    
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
        'sort_by': sort_by,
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
        target_user.first_name = request.POST.get('first_name', target_user.first_name)
        target_user.last_name = request.POST.get('last_name', target_user.last_name)
        target_user.email = request.POST.get('email', target_user.email)
        target_user.phone_number = request.POST.get('phone_number', target_user.phone_number)
        target_user.is_active = request.POST.get('is_active') == 'on'
        
        # Rolni o'zgartirish - faqat superuser admin/finance roliga o'tkazishi mumkin
        new_role = request.POST.get('user_type')
        
        if request.user.is_superuser:
            # Superuser istalgan rolni bera oladi (lekin is_superuser ni o'zgartira olmaydi)
            if new_role in ['student', 'teacher', 'admin']:
                target_user.user_type = new_role
        else:
            # Oddiy admin faqat student/teacher berishi mumkin
            allowed_roles = ['student', 'teacher']
            if new_role in allowed_roles:
                target_user.user_type = new_role
            elif new_role in ['admin', 'finance']:
                messages.error(request, "Sizda bu rolni berish huquqi yo'q.")
                return redirect('boshqaruv:user_edit', user_id=target_user.id)
        
        target_user.save()
        
        # Admin profilini yangilash
        if target_user.user_type == 'admin':
            admin_profile, created = AdminProfile.objects.get_or_create(user=target_user)
            admin_profile.department = request.POST.get('department', admin_profile.department)
            admin_profile.can_manage_users = request.POST.get('can_manage_users') == 'on'
            admin_profile.save()
        
        messages.success(request, f"{target_user.username} foydalanuvchisi muvaffaqiyatli yangilandi.")
        return redirect('boshqaruv:user_list')
    
    context = {
        'target_user': target_user,
        'is_superuser': request.user.is_superuser,
    }
    
    return render(request, 'boshqaruv/user_edit.html', context)


@login_required
@admin_required
def teacher_permissions(request):
    """Ustozlar uchun fan ruxsatlari - barcha adminlar uchun"""
    # Qidiruv
    search_query = request.GET.get('q', '')
    
    permissions = TeacherSubjectPermission.objects.select_related(
        'teacher', 'granted_by'
    ).all()
    
    if search_query:
        permissions = permissions.filter(
            Q(teacher__username__icontains=search_query) |
            Q(teacher__first_name__icontains=search_query) |
            Q(teacher__last_name__icontains=search_query) |
            Q(subject__icontains=search_query)
        )
    
    permissions = permissions.order_by('-granted_at')
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(permissions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Ruxsat berish uchun o'qituvchilar va fanlar ro'yxati
    teachers = CustomUser.objects.filter(user_type='teacher').order_by('username')
    
    # Mavjud app_label lar
    app_labels = [
        ('attestatsiya', 'Attestatsiya'),
        ('dtm', 'DTM'),
        ('ielts', 'IELTS'),
        ('sat', 'SAT'),
        ('milliy', 'Milliy'),
        ('core', 'Umumiy'),
    ]
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'teachers': teachers,
        'app_labels': app_labels,
    }
    
    return render(request, 'boshqaruv/teacher_permissions.html', context)


@login_required
@admin_required
def grant_permission(request):
    """Ustozga ruxsat berish - barcha adminlar uchun"""
    if request.method != 'POST':
        return redirect('boshqaruv:teacher_permissions')
    
    teacher_id = request.POST.get('teacher_id')
    app_label = request.POST.get('app_label')
    subject_name = request.POST.get('subject_name', '')
    
    if not teacher_id or not app_label:
        messages.error(request, "Barcha maydonlarni to'ldiring.")
        return redirect('boshqaruv:teacher_permissions')
    
    teacher = get_object_or_404(CustomUser, id=teacher_id, user_type='teacher')
    
    # Ruxsat yaratish yoki yangilash
    permission, created = TeacherSubjectPermission.objects.update_or_create(
        teacher=teacher,
        app_label=app_label,
        defaults={
            'subject': subject_name,
        }
    )
    
    if created:
        messages.success(request, f"{teacher.username} ustozga {app_label} uchun ruxsat berildi.")
    else:
        messages.success(request, f"{teacher.username} ustozning {app_label} ruxsatlari yangilandi.")
    
    return redirect('boshqaruv:teacher_permissions')


@login_required
@admin_required
def revoke_permission(request, permission_id):
    """Ustoz ruxsatini bekor qilish - barcha adminlar uchun"""
    permission = get_object_or_404(TeacherSubjectPermission, id=permission_id)
    
    if request.method == 'POST':
        teacher_name = permission.teacher.username
        app_name = permission.subject if permission.subject else permission.app_label
        permission.delete()
        messages.success(request, f"{teacher_name} ustozning {app_name} ruxsati bekor qilindi.")
    
    return redirect('boshqaruv:teacher_permissions')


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
@superuser_required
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
        messages.error(request, "Faqat student yoki o'qituvchini admin qila olasiz.")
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
