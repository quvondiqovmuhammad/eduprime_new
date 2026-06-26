import requests
import uuid

from decimal import Decimal

from django.shortcuts import redirect, render, get_object_or_404
from django.http import Http404
from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import transaction
from lms.models import Test, TestPurchase, Question
from .forms import CustomPasswordChangeForm, CustomSetPasswordForm
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count

from .models import CustomUser, Wallet, Transaction
from .decorators import admin_required, superadmin_required


def home_view(request):
    if request.user.is_authenticated:
        # Tizim egasi uchun (Yangi)
        if request.user.user_type == 'superadmin':
            return redirect('superadmin_dashboard')
        
        # Dasturchi/Menejerlar uchun (Yangi)
        elif request.user.user_type == 'admin':
            return redirect('admin_dashboard')
            
        # Moliya bo'limi uchun
        elif request.user.user_type == 'finance':
            return redirect('finance_dashboard')
            
        # O'qituvchilar uchun
        elif request.user.user_type == 'teacher':
            return redirect('lms:teacher_dashboard')
            
    # Hech kim kirmagan bo'lsa yoki oddiy o'quvchi bo'lsa
    return render(request, 'home.html')


def login_view(request):
    if request.method == 'POST' and 'email' in request.POST:
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        
        try:
            user = CustomUser.objects.get(email=email)
            if user.check_password(password):
                login(request, user)
                if user.user_type == 'finance':
                    return redirect('finance_dashboard')
                return redirect('home')
            else:
                messages.error(request, "Email yoki parol noto'g'ri.")
        except CustomUser.DoesNotExist:
            messages.error(request, "Email yoki parol noto'g'ri.")
            
    return render(request, 'login.html')


@login_required
def profile_view(request):
    # Determine which password form to use
    if request.user.has_usable_password():
        PasswordForm = CustomPasswordChangeForm
    else:
        PasswordForm = CustomSetPasswordForm

    password_form = PasswordForm(request.user)

    if request.method == 'POST':
        # Handle Password Form
        if 'change_password' in request.POST:
            password_form = PasswordForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Parolingiz muvaffaqiyatli yangilandi!')
                return redirect('profile')
            else:
                for error in password_form.errors.values():
                    messages.error(request, error)
        
        # Handle Profile Info Form
        elif 'update_profile' in request.POST:
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            new_username = request.POST.get('username', '').strip()

            user = request.user
            user.first_name = first_name
            user.last_name = last_name
            
            if 'delete_avatar' in request.POST:
                if user.avatar:
                    user.avatar.delete()
                    messages.success(request, "Profil rasmi o'chirildi.")
                return redirect('profile')
            
            if 'avatar' in request.FILES:
                if user.avatar:
                    user.avatar.delete()
                user.avatar = request.FILES['avatar']

            if not user.is_username_set and new_username and new_username != user.username:
                if CustomUser.objects.filter(username=new_username).exclude(id=user.id).exists():
                    messages.error(request, "Bu username allaqachon band. Iltimos, boshqasini tanlang.")
                else:
                    user.username = new_username
                    user.is_username_set = True
                    messages.success(request, "Profil muvaffaqiyatli saqlandi!")
            else:
                messages.success(request, "Profil ma'lumotlari yangilandi!")
                
            user.save()
            return redirect('profile')
            
    context = {
        'user': request.user,
        'password_form': password_form,
    }
    return render(request, 'profile.html', context)


@login_required
def delete_account_view(request):
    if request.method == 'POST':
        user = request.user
        user.is_active = False  # Soft delete to preserve related financial data
        user.save()
        logout(request)
        messages.success(request, "Hisobingiz muvaffaqiyatli muzlatildi (o'chirildi).")
        return redirect('home')
    return redirect('profile')


def google_login(request):
    google_auth_url = "https://accounts.google.com/o/oauth2/v2/auth"
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account",
    }
    url = requests.Request("GET", google_auth_url, params=params).prepare().url
    return redirect(url)


def google_callback(request):
    code = request.GET.get("code")
    if not code:
        return redirect('login')

    # 1. Get access token
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code,
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code",
    }
    response = requests.post(token_url, data=data)
    access_token = response.json().get("access_token")

    # 2. Get user info
    user_info_url = "https://www.googleapis.com/oauth2/v3/userinfo"
    headers = {"Authorization": f"Bearer {access_token}"}
    user_info = requests.get(user_info_url, headers=headers).json()

    # 3. Authenticate or Create User
    google_id = user_info.get("sub")
    email = user_info.get("email")
    first_name = user_info.get("given_name", "")
    last_name = user_info.get("family_name", "")

    user, created = CustomUser.objects.get_or_create(google_id=google_id, defaults={
        'username': email.split('@')[0] + str(uuid.uuid4())[:4],
        'email': email,
        'first_name': first_name,
        'last_name': last_name,
    })
    
    # Ensure new Google users don't have a blank usable password
    if created:
        user.set_unusable_password()
        user.save()
    
    login(request, user)
    return redirect('home')


def logout_view(request):
    logout(request)
    return redirect('home')


def courses_view(request):
    # Fetch active tests
    active_tests = Test.objects.filter(status='active').select_related('author')
    
    # Group by subject
    subjects_data = {}
    subject_choices_dict = dict(CustomUser.SUBJECT_CHOICES)
    
    for test in active_tests:
        subj_code = test.author.subject
        if subj_code:
            if subj_code not in subjects_data:
                subjects_data[subj_code] = {
                    'code': subj_code,
                    'name': subject_choices_dict.get(subj_code, subj_code),
                    'test_count': 0
                }
            subjects_data[subj_code]['test_count'] += 1
            
    context = {
        'subjects': subjects_data.values()
    }
    return render(request, 'student/courses.html', context)


def subject_tests_view(request, subject_code):
    # Fetch active tests for the specific subject
    active_tests = Test.objects.filter(status='active', author__subject=subject_code).order_by('created_at')
    
    subject_name = dict(CustomUser.SUBJECT_CHOICES).get(subject_code, subject_code)
    
    context = {
        'tests': active_tests,
        'subject_name': subject_name,
        'subject_code': subject_code
    }
    return render(request, 'student/subject_tests.html', context)


@login_required
def topup_view(request):
    return render(request, 'student/topup.html')


@login_required
def wallet_dashboard_view(request):
    wallet = request.user.wallet
    transactions = wallet.transactions.all().order_by('-created_at')
    
    # Calculate totals for the chart
    total_income = sum(t.amount for t in transactions if t.transaction_type == 'deposit')
    total_expense = sum(t.amount for t in transactions if t.transaction_type in ['withdrawal', 'purchase'])
    
    context = {
        'wallet': wallet,
        'transactions': transactions,
        'total_income': total_income,
        'total_expense': total_expense,
    }
    return render(request, 'student/wallet_dashboard.html', context)


@login_required
def change_password_view(request):
    if request.method == 'POST':
        # Use Django's built-in forms for absolute security and native validation
        if request.user.has_usable_password():
            form = CustomPasswordChangeForm(request.user, request.POST)
        else:
            form = CustomSetPasswordForm(request.user, request.POST)
            
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Parolingiz muvaffaqiyatli yangilandi va xavfsizlik kuchaytirildi!")
        else:
            # Extract and show form errors
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")
                    
        return redirect(request.META.get('HTTP_REFERER', 'profile'))
        
    return redirect('home')


@login_required
def finance_profile_view(request):
    if request.user.user_type not in ['finance', 'superadmin']:
        return redirect('home')
        
    if request.method == 'POST':
        user = request.user
        if 'delete_avatar' in request.POST:
            if user.avatar:
                user.avatar.delete()
                messages.success(request, "Profil rasmi o'chirildi.")
            return redirect('finance_profile')
        if 'avatar' in request.FILES:
            if user.avatar:
                user.avatar.delete()
            user.avatar = request.FILES['avatar']
            user.save()
            messages.success(request, "Profil rasmi yangilandi.")
            return redirect('finance_profile')
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.save()
        messages.success(request, "Profil ma'lumotlari muvaffaqiyatli yangilandi!")
        return redirect('finance_profile')
        
    return render(request, 'finance/finance_profile.html')


@login_required
def finance_dashboard_view(request):
    # Only allow finance and superadmin roles
    if request.user.user_type not in ['finance', 'superadmin']:
        messages.error(request, "Bu sahifaga kirish huquqingiz yo'q.")
        return redirect('home')

    if request.method == 'POST':
        user_id = request.POST.get('unique_id')
        amount_str = request.POST.get('amount')
        operation_type = request.POST.get('operation_type', 'kirim')
        
        try:
            amount = Decimal(amount_str)
            if amount <= 0:
                messages.error(request, "Summa noldan katta bo'lishi kerak.")
                return redirect('finance_dashboard')
                
            with transaction.atomic():
                target_user = CustomUser.objects.get(unique_id=user_id)
                # Lock the wallet row until the transaction completes
                wallet = Wallet.objects.select_for_update().get(user=target_user)
                
                if operation_type == 'chiqim':
                    if wallet.balance < amount:
                        messages.error(request, f"Xatolik: Foydalanuvchi balansida yetarli mablag' yo'q. Joriy balans: {wallet.balance} UZS")
                    else:
                        wallet.balance -= amount
                        wallet.save()
                        Transaction.objects.create(
                            wallet=wallet,
                            sender=request.user,
                            amount=amount,
                            transaction_type='withdrawal',
                            description=f"Moliya bo'limi tomonidan pul yechib olindi (Xodim: {request.user.username})"
                        )
                        messages.success(request, f"{target_user.first_name} (ID: {user_id}) hisobidan {amount} UZS yechib olindi (Chiqim)!")
                else:
                    wallet.balance += amount
                    wallet.save()
                    Transaction.objects.create(
                        wallet=wallet,
                        sender=request.user,
                        amount=amount,
                        transaction_type='deposit',
                        description=f"Moliya bo'limi tomonidan to'ldirildi (Xodim: {request.user.username})"
                    )
                    messages.success(request, f"{target_user.first_name} (ID: {user_id}) hisobiga {amount} UZS tushirildi (Kirim)!")
                    
        except CustomUser.DoesNotExist:
            messages.error(request, f"ID: {user_id} bo'lgan foydalanuvchi topilmadi.")
        except Exception as e:
            messages.error(request, "Xatolik yuz berdi. Summani to'g'ri kiriting.")
            
        return redirect('finance_dashboard')

    # Get all transactions for the history table
    all_transactions = Transaction.objects.all().order_by('-created_at')[:100]
    
    context = {
        'transactions': all_transactions
    }
    return render(request, 'finance/finance_dashboard.html', context)


@login_required
@admin_required
def admin_dashboard_view(request):
    total_users = CustomUser.objects.count()
    recent_users = CustomUser.objects.order_by('-created_at')[:10]
    total_tests = Test.objects.count()
    
    context = {
        'total_users': total_users,
        'recent_users': recent_users,
        'total_tests': total_tests,
    }
    return render(request, 'users/admin_dashboard.html', context)


@login_required
@superadmin_required
def superadmin_dashboard_view(request):
    total_users = CustomUser.objects.count()
    student_count = CustomUser.objects.filter(user_type='student').count()
    teacher_count = CustomUser.objects.filter(user_type='teacher').count()
    admin_count = CustomUser.objects.filter(user_type='admin').count()
    finance_count = CustomUser.objects.filter(user_type='finance').count()
    superadmin_count = CustomUser.objects.filter(user_type='superadmin').count()

    total_balance = sum(w.balance for w in Wallet.objects.all())

    # Structured list: (label, count, icon, color, url_name)
    role_cards = [
        ("O'quvchilar",   student_count,   'fas fa-user-graduate',     'bg-blue-50 text-blue-500',    'superadmin_students_list'),
        ("Ustozlar",       teacher_count,   'fas fa-chalkboard-teacher','bg-purple-50 text-purple-500', 'superadmin_teachers_list'),
        ("Menejerlar",     admin_count,     'fas fa-user-tie',          'bg-indigo-50 text-indigo-500', 'superadmin_managers_list'),
        ("Moliyachilar",   finance_count,   'fas fa-money-bill-wave',   'bg-green-50 text-green-500',   'superadmin_finance_list'),
        ("Tizim Egaslari", superadmin_count,'fas fa-crown',             'bg-amber-100 text-amber-600',  'superadmin_users_list'),
    ]

    today = timezone.now()
    users_today = CustomUser.objects.filter(date_joined__date=today.date()).count()
    users_this_month = CustomUser.objects.filter(date_joined__year=today.year, date_joined__month=today.month).count()
    users_this_year = CustomUser.objects.filter(date_joined__year=today.year).count()

    context = {
        'total_users': total_users,
        'total_balance': total_balance,
        'role_cards': role_cards,
        'users_today': users_today,
        'users_this_month': users_this_month,
        'users_this_year': users_this_year,
    }
    return render(request, 'superadmin/dashboard.html', context)


@login_required
@superadmin_required
def superadmin_users_list(request):
    role_filter = request.GET.get('role')
    if role_filter:
        users = CustomUser.objects.filter(user_type=role_filter).select_related('wallet').order_by('-date_joined')
    else:
        users = CustomUser.objects.all().select_related('wallet').order_by('-date_joined')

    context = {
        'users': users,
        'role_filter': role_filter,
    }
    return render(request, 'superadmin/users_list.html', context)


@login_required
@superadmin_required
def superadmin_user_edit(request, user_id):
    target_user = CustomUser.objects.select_related('wallet').get(id=user_id)

    if request.method == 'POST':
        new_user_type = request.POST.get('user_type', target_user.user_type)
        new_subject   = request.POST.get('subject', '').strip()
        is_already_superadmin = (target_user.user_type == 'superadmin')

        # ── Guard 1: block promoting anyone to superadmin ────────────
        if new_user_type == 'superadmin' and not is_already_superadmin:
            messages.error(request, "Boshqa foydalanuvchilarni Superadmin qilish taqiqlangan!")
            context = {
                'target_user': target_user,
                'user_type_choices': CustomUser.USER_TYPE_CHOICES,
                'subject_choices': CustomUser.SUBJECT_CHOICES,
            }
            return render(request, 'superadmin/user_edit.html', context)

        # ── Guard 2: teacher must have a subject ──────────────────────
        if new_user_type == 'teacher' and not new_subject:
            messages.error(request, "Ustoz uchun fanni tanlash majburiy!")
            context = {
                'target_user': target_user,
                'user_type_choices': CustomUser.USER_TYPE_CHOICES,
                'subject_choices': CustomUser.SUBJECT_CHOICES,
            }
            return render(request, 'superadmin/user_edit.html', context)

        # ── Basic fields ─────────────────────────────────────────────
        target_user.first_name = request.POST.get('first_name', target_user.first_name).strip()
        target_user.last_name  = request.POST.get('last_name',  target_user.last_name).strip()
        target_user.email      = request.POST.get('email',      target_user.email).strip()
        target_user.user_type  = new_user_type
        target_user.subject    = new_subject or None

        # ── Permission toggles ────────────────────────────────────────
        target_user.is_active = 'is_active' in request.POST
        target_user.is_staff  = 'is_staff'  in request.POST
        # Guard 3: is_superuser can only remain True if already superadmin
        target_user.is_superuser = target_user.is_superuser if is_already_superadmin else False

        # ── Optional password reset ───────────────────────────────────
        new_password = request.POST.get('new_password', '').strip()
        if new_password:
            target_user.set_password(new_password)

        target_user.save()
        messages.success(request, f"'{target_user}' foydalanuvchisi muvaffaqiyatli yangilandi.")
        return redirect('superadmin_users_list')

    context = {
        'target_user': target_user,
        'user_type_choices': CustomUser.USER_TYPE_CHOICES,
        'subject_choices': CustomUser.SUBJECT_CHOICES,
    }
    return render(request, 'superadmin/user_edit.html', context)


@login_required
@superadmin_required
def superadmin_user_delete(request, user_id):
    target_user = CustomUser.objects.get(id=user_id)

    if request.method == 'POST':
        name = str(target_user)
        target_user.delete()
        messages.success(request, f"'{name}' foydalanuvchisi tizimdan o'chirildi.")
        return redirect('superadmin_users_list')

    context = {
        'target_user': target_user,
    }
    return render(request, 'superadmin/user_confirm_delete.html', context)


# ─────────────────────────────────────────────────────────────────────────────
#  Role-specific management panels
# ─────────────────────────────────────────────────────────────────────────────

@login_required
@superadmin_required
def superadmin_students_list(request):
    users = CustomUser.objects.filter(user_type='student').select_related('wallet').order_by('-date_joined')
    context = {'users': users, 'panel_title': "O'quvchilar Paneli", 'role': 'student'}
    return render(request, 'superadmin/students_list.html', context)


@login_required
@superadmin_required
def superadmin_teachers_list(request):
    users = CustomUser.objects.filter(user_type='teacher').select_related('wallet').order_by('-date_joined')
    context = {'users': users, 'panel_title': "Ustozlar Paneli", 'role': 'teacher'}
    return render(request, 'superadmin/teachers_list.html', context)


@login_required
@superadmin_required
def superadmin_managers_list(request):
    users = CustomUser.objects.filter(user_type='admin').select_related('wallet').order_by('-date_joined')
    context = {'users': users, 'panel_title': "Menejerlar Paneli", 'role': 'admin'}
    return render(request, 'superadmin/managers_list.html', context)


@login_required
@superadmin_required
def superadmin_finance_list(request):
    users = CustomUser.objects.filter(user_type='finance').select_related('wallet').order_by('-date_joined')
    context = {'users': users, 'panel_title': "Moliyachilar Paneli", 'role': 'finance'}
    return render(request, 'superadmin/finance_list.html', context)


@login_required
@superadmin_required
def superadmin_manage_balance(request, user_id):
    target_user = CustomUser.objects.select_related('wallet').get(id=user_id)

    # ── Strict Security Guard ──────────────────────────────────────────
    if target_user.user_type in ['superadmin', 'admin', 'finance']:
        messages.error(request, "Tizim xodimlarining balansiga o'zgartirish kiritish taqiqlangan!")
        return redirect('superadmin_user_edit', user_id=user_id)
    # ──────────────────────────────────────────────────────────────────

    # Get or create wallet defensively
    wallet, _ = Wallet.objects.get_or_create(user=target_user)

    if request.method == 'POST':
        action = request.POST.get('action')          # 'add' or 'subtract'
        try:
            from decimal import Decimal
            amount = Decimal(request.POST.get('amount', '0').strip())
        except Exception:
            messages.error(request, "Noto'g'ri miqdor kiritildi.")
            return redirect('superadmin_user_edit', user_id=user_id)

        if amount <= 0:
            messages.error(request, "Miqdor 0 dan katta bo'lishi kerak.")
            return redirect('superadmin_user_edit', user_id=user_id)

        if action == 'add':
            wallet.balance += amount
            tx_type = 'deposit'
            tx_desc = f"Superadmin tomonidan qo'shildi: +{amount} UZS"
        elif action == 'subtract':
            if amount > wallet.balance:
                messages.error(request, f"Yechib olish miqdori ({amount} UZS) joriy balansdan ({wallet.balance} UZS) ko'p.")
                return redirect('superadmin_user_edit', user_id=user_id)
            wallet.balance -= amount
            tx_type = 'withdrawal'
            tx_desc = f"Superadmin tomonidan yechildi: -{amount} UZS"
        else:
            messages.error(request, "Noto'g'ri amal tanlandi.")
            return redirect('superadmin_user_edit', user_id=user_id)

        wallet.save()

        # Record transaction if the model is available
        try:
            Transaction.objects.create(
                wallet=wallet,
                sender=request.user,
                amount=amount,
                transaction_type=tx_type,
                description=tx_desc,
            )
        except Exception:
            pass  # Transaction model may not be imported; balance is already saved

        messages.success(request, f"'{target_user}' balansiga {action == 'add' and '+' or '-'}{amount} UZS muvaffaqiyatli qo'llandi. Yangi balans: {wallet.balance} UZS")

    return redirect('superadmin_user_edit', user_id=user_id)


@login_required
@superadmin_required
def superadmin_transactions_list(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    quick_filter = request.GET.get('filter')

    # Default to this_month if no filters are applied
    if not quick_filter and not start_date and not end_date:
        quick_filter = 'this_month'

    today = timezone.now().date()

    if not (start_date or end_date) and quick_filter:
        if quick_filter == 'today':
            start_date = end_date = today
        elif quick_filter == 'yesterday':
            start_date = end_date = today - timedelta(days=1)
        elif quick_filter == 'this_week':
            start_date = today - timedelta(days=today.weekday())
            end_date = today
        elif quick_filter == 'this_month':
            start_date = today.replace(day=1)
            end_date = today
        elif quick_filter == 'this_year':
            start_date = today.replace(month=1, day=1)
            end_date = today

        if start_date:
            start_date = start_date.strftime('%Y-%m-%d')
        if end_date:
            end_date = end_date.strftime('%Y-%m-%d')

    # Fetch normal wallet transactions (excluding purchases to avoid duplicates)
    transactions = Transaction.objects.exclude(transaction_type='purchase').select_related('wallet__user', 'sender').all()
    # Fetch test purchases (this gives us clear Sender and Receiver)
    purchases = TestPurchase.objects.select_related('student', 'test__author').all()
    
    if start_date:
        transactions = transactions.filter(created_at__date__gte=start_date)
        purchases = purchases.filter(purchased_at__date__gte=start_date)
    if end_date:
        transactions = transactions.filter(created_at__date__lte=end_date)
        purchases = purchases.filter(purchased_at__date__lte=end_date)

    unified_list = []
    
    for t in transactions:
        user_display = f"{t.wallet.user.get_full_name() or t.wallet.user.username} ({t.wallet.user.get_user_type_display()})"
        
        if t.transaction_type == 'deposit':
            kimga = user_display
            holati = 'Kirim'
            color = 'emerald'
            icon = 'fa-arrow-down'
        elif t.transaction_type == 'withdrawal':
            kimga = user_display
            holati = 'Chiqim (Yechib olish)'
            color = 'rose'
            icon = 'fa-arrow-up'
        else:
            continue
            
        unified_list.append({
            'date': t.created_at,
            'amount': t.amount,
            'sender': t.sender,
            'kimga': kimga,
            'holati': holati,
            'description': t.description,
            'color': color,
            'icon': icon
        })
        
    for p in purchases:
        teacher_subject = dict(CustomUser.SUBJECT_CHOICES).get(p.test.author.subject, '')
        subject_str = f" ({teacher_subject})" if teacher_subject else ""
        kimga = f"{p.test.author.get_full_name() or p.test.author.username} (Ustoz{subject_str})"
        
        unified_list.append({
            'date': p.purchased_at,
            'amount': p.amount,
            'sender': p.student,
            'kimga': kimga,
            'holati': 'Test xaridi',
            'description': f"'{p.test.title}' testi xarid qilindi",
            'color': 'indigo',
            'icon': 'fa-shopping-cart'
        })
        
    # Sort unified list by date descending
    unified_list.sort(key=lambda x: x['date'], reverse=True)
    
    context = {
        'transactions': unified_list,
        'start_date': start_date,
        'end_date': end_date,
        'quick_filter': quick_filter,
    }
    return render(request, 'superadmin/transactions_list.html', context)


@login_required
@superadmin_required
def superadmin_subjects_list(request):
    # Since Subject is a choice field on CustomUser, we group tests by author's subject
    subject_counts = Test.objects.values('author__subject').annotate(test_count=Count('id'))
    
    count_dict = {item['author__subject']: item['test_count'] for item in subject_counts if item['author__subject']}
    
    subjects_list = []
    for key, name in CustomUser.SUBJECT_CHOICES:
        subjects_list.append({
            'key': key,
            'name': name,
            'test_count': count_dict.get(key, 0)
        })
        
    context = {
        'subjects': subjects_list
    }
    return render(request, 'superadmin/subjects_list.html', context)


@login_required
@superadmin_required
def superadmin_subject_tests(request, subject_code):
    subject_dict = dict(CustomUser.SUBJECT_CHOICES)
    if subject_code not in subject_dict:
        raise Http404("Fan topilmadi")
        
    subject_name = subject_dict[subject_code]
    
    # Fetch tests authored by teachers of this subject, along with their question counts
    tests = Test.objects.filter(author__subject=subject_code).annotate(
        question_count=Count('questions')
    ).select_related('author').order_by('-created_at')
    
    context = {
        'subject_name': subject_name,
        'subject_code': subject_code,
        'tests': tests,
    }
    return render(request, 'superadmin/subject_tests_list.html', context)


@login_required
@superadmin_required
def superadmin_test_edit(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    
    if request.method == 'POST':
        test.title = request.POST.get('title', test.title)
        test.description = request.POST.get('description', test.description)
        test.price = request.POST.get('price', test.price)
        test.time_limit = request.POST.get('time_limit', test.time_limit)
        test.status = request.POST.get('status', test.status)
        test.youtube_link = request.POST.get('youtube_link', test.youtube_link)
        test.save()
        messages.success(request, f"'{test.title}' muvaffaqiyatli saqlandi.")
        return redirect('superadmin_test_edit', test_id=test.id)
        
    questions = test.questions.all().order_by('order', 'id')
    
    context = {
        'test': test,
        'questions': questions
    }
    return render(request, 'superadmin/test_edit.html', context)


@login_required
@superadmin_required
def superadmin_question_edit(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    answers = question.answers.all().order_by('id')
    
    if request.method == 'POST':
        # Update Question Text
        question.text = request.POST.get('text', question.text)
        question.save()
        
        # Update Answers and is_correct logic
        correct_answer_id = request.POST.get('correct_answer')
        
        for answer in answers:
            # Get the new text for this specific answer ID
            new_text = request.POST.get(f'answer_{answer.id}')
            if new_text is not None:
                answer.text = new_text
            
            # Check if this answer is the selected correct answer
            if str(answer.id) == correct_answer_id:
                answer.is_correct = True
            else:
                answer.is_correct = False
                
            answer.save()
            
        messages.success(request, "Savol va javoblar muvaffaqiyatli saqlandi.")
        return redirect('superadmin_test_edit', test_id=question.test.id)
        
    context = {
        'question': question,
        'answers': answers,
    }
    return render(request, 'superadmin/question_edit.html', context)
