import requests
import uuid

from decimal import Decimal

from django.shortcuts import redirect, render
from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import transaction
from lms.models import Test
from .forms import CustomPasswordChangeForm, CustomSetPasswordForm
from django.contrib import messages

from .models import CustomUser, Wallet, Transaction


def home_view(request):
    if request.user.is_authenticated:
        if request.user.user_type == 'finance':
            return redirect('finance_dashboard')
        elif request.user.user_type in ['teacher', 'admin']:
            return redirect('lms:teacher_dashboard')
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
