import requests
import uuid
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required

from django.contrib import messages
from boshqaruv.utils import get_user_profile_data

from .models import CustomUser

def home_view(request):
    # Fully authenticated staff users redirect to dashboard_dispatcher immediately
    if request.user.is_authenticated:
        if request.user.user_type != 'student' or request.user.is_superuser:
            return redirect('users:dashboard_dispatcher')
    else:
        # Check for identity cookie for staff roles
        from django.core.signing import loads, BadSignature, SignatureExpired
        cookie_val = request.COOKIES.get('staff_identity_token')
        if cookie_val:
            try:
                data = loads(cookie_val, max_age=30*86400)
                user_id = data.get('user_id')
                if user_id:
                    import time
                    request.session['pending_2fa_user_id'] = user_id
                    request.session['pending_2fa_timestamp'] = time.time()
                    return redirect('users:confirm_password')
            except (BadSignature, SignatureExpired):
                pass # Cookie invalid, fall through to normal homepage

    # Anonymous users or students see the public homepage
    return render(request, 'home.html')

def login_view(request):
    if not request.user.is_authenticated:
        from django.core.signing import loads, BadSignature, SignatureExpired
        cookie_val = request.COOKIES.get('staff_identity_token')
        if cookie_val:
            try:
                data = loads(cookie_val, max_age=30*86400)
                user_id = data.get('user_id')
                if user_id:
                    import time
                    request.session['pending_2fa_user_id'] = user_id
                    request.session['pending_2fa_timestamp'] = time.time()
                    return redirect('users:confirm_password')
            except (BadSignature, SignatureExpired):
                pass
                
    if request.method == 'POST' and 'login' in request.POST:
        login_val = request.POST.get('login', '').strip()
        password = request.POST.get('password', '')
        
        from django.db.models import Q
        
        try:
            # Qidiruv email Yoki username orqali amalga oshiriladi
            user = CustomUser.objects.get(Q(email=login_val) | Q(username=login_val))
            # Reject staff accounts from using direct password login
            if user.user_type != 'student' or user.is_superuser or user.is_staff:
                messages.error(request, "Bu turdagi hisoblar uchun avval Google orqali kiring.")
                return redirect('users:login')
                
            if user.check_password(password):
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                return redirect('users:dashboard_dispatcher')
            else:
                messages.error(request, "Login/Email yoki parol noto'g'ri.")
        except CustomUser.DoesNotExist:
            messages.error(request, "Login/Email yoki parol noto'g'ri.")
        except CustomUser.MultipleObjectsReturned:
            messages.error(request, "Ushbu ma'lumotlarga ega bir nechta foydalanuvchi topildi. Iltimos adminga murojaat qiling.")
            
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('users:home')

@login_required
def profile_view(request):
    user = request.user
    
    if request.method == 'POST':
        # 1. Rasm o'chirish
        if 'delete_avatar' in request.POST:
            if user.avatar:
                user.avatar.delete(save=False)
                user.avatar = None
                user.save()
                messages.success(request, "Profil rasmi o'chirildi.")
            return redirect('users:profile')

        # 2. Ma'lumotlarni saqlash
        if 'update_profile' in request.POST:
            user.first_name = request.POST.get('first_name', '').strip()
            user.last_name = request.POST.get('last_name', '').strip()
            user.country = request.POST.get('country', 'uz')
            user.interface_language = request.POST.get('interface_language', 'uz')
            
            new_username = request.POST.get('username', '').strip()

            # Rasm yuklash
            if 'avatar' in request.FILES:
                if user.avatar:
                    user.avatar.delete(save=False)
                user.avatar = request.FILES['avatar']

            # Username logikasi
            if not user.is_username_set and new_username and new_username != user.username:
                from .models import CustomUser
                if CustomUser.objects.filter(username=new_username).exclude(id=user.id).exists():
                    messages.error(request, "Bu username band. Boshqasini tanlang.")
                    return redirect('users:profile')
                else:
                    user.username = new_username
                    user.is_username_set = True

            user.save()
            messages.success(request, "Profil ma'lumotlari muvaffaqiyatli saqlandi!")
            return redirect('users:profile')

    context = {'user': user}
    
    if user.user_type == 'teacher':
        test_ruxsatlari = []
        from users.models import ExamPermission
        from boshqaruv.views import APP_LABELS
        granted_perms = ExamPermission.objects.filter(teacher=user).values_list('exam_type', flat=True)
        for code, name in APP_LABELS.items():
            if code in granted_perms:
                test_ruxsatlari.append({'code': code, 'name': name, 'status': 'qualified'})
        context['test_ruxsatlari'] = test_ruxsatlari
        
    context.update(get_user_profile_data(user))
    
    if user.user_type != 'student' or user.is_superuser:
        template_name = 'users/profile_panel.html'
    else:
        template_name = 'users/profile.html'
        
    return render(request, template_name, context)

@login_required
def change_password_view(request):
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password1 = request.POST.get('new_password1')
        new_password2 = request.POST.get('new_password2')

        if not request.user.check_password(old_password):
            messages.error(request, "Eski parol noto'g'ri kiritildi.")
        elif new_password1 != new_password2:
            messages.error(request, "Yangi parollar bir-biriga mos kelmadi.")
        elif len(new_password1) < 8:
            messages.error(request, "Parol kamida 8 ta belgidan iborat bo'lishi kerak.")
        else:
            request.user.set_password(new_password1)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Parolingiz muvaffaqiyatli o'zgartirildi!")
            
    return redirect('users:profile')

@login_required
def delete_account_view(request):
    if request.user.user_type != 'student':
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("Faqat o'quvchilar o'z hisoblarini o'chirishi mumkin.")
        
    if request.method == 'POST':
        user = request.user
        user.is_active = False # Soft delete
        user.save()
        from django.contrib.auth import logout
        logout(request)
        messages.success(request, "Hisobingiz muvaffaqiyatli o'chirildi.")
        return redirect('users:home')
    return redirect('users:profile')

@login_required
def dashboard_dispatcher(request):
    """Foydalanuvchi roliga qarab uni o'z kabinetiga yo'naltiradi"""
    user = request.user
    
    if user.is_superuser:
        return redirect('boshqaruv:dashboard')
    elif user.user_type == 'admin':
        return redirect('boshqaruv:dashboard')
    elif user.user_type == 'teacher':
        return redirect('users:teacher_dashboard') 
    elif user.user_type == 'finance':
        return redirect('boshqaruv:finance')
        
    return redirect('users:home')

from attestatsiya.models import AttestatsiyaTestAttempt

@login_required
def student_dashboard(request):
    """O'quvchilar uchun asosiy testlar katalogi (6 ta kartochka) va natijalar"""
    # Xavfsizlik tekshiruvi
    if request.user.user_type != 'student':
        return redirect('users:dashboard_dispatcher')
    
    # Get recent test attempts with results
    recent_attempts = AttestatsiyaTestAttempt.objects.filter(
        student=request.user,
        is_submitted=True
    ).select_related('test', 'result').order_by('-completed_at')[:5]
    
    return render(request, 'student/dashboard.html', {'recent_attempts': recent_attempts})

# ==========================================
# GOOGLE AUTHENTICATION LOGIC
# ==========================================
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
    try:
        code = request.GET.get("code")
        if not code:
            messages.error(request, "Google'dan ruxsat kodi olinmadi.")
            return redirect('users:login')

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
        response_data = response.json()
        
        if "error" in response_data:
            print(f"GOOGLE TOKEN ERROR: {response_data}")
            messages.error(request, "Google bilan ulanishda xatolik (Token).")
            return redirect('users:login')
            
        access_token = response_data.get("access_token")

        # 2. Get user info
        user_info_url = "https://www.googleapis.com/oauth2/v3/userinfo"
        headers = {"Authorization": f"Bearer {access_token}"}
        user_info_response = requests.get(user_info_url, headers=headers)
        user_info = user_info_response.json()

        # 3. Authenticate or Create User
        google_id = user_info.get("sub")
        email = user_info.get("email")
        first_name = user_info.get("given_name", "")
        last_name = user_info.get("family_name", "")

        if not email:
            messages.error(request, "Google akkauntingizda email mavjud emas.")
            return redirect('users:login')

        # Avval barcha ushbu emailga ega foydalanuvchilarni qidiramiz
        users_with_email = CustomUser.objects.filter(email=email)

        if users_with_email.exists():
            # 1. To'g'ridan-to'g'ri mos keluvchi google_id borligini tekshiramiz
            user = users_with_email.filter(google_id=google_id).first()
            
            if not user:
                # 2. Agar mos keluvchi yo'q bo'lsa, google_id si bo'sh bo'lgan birinchi userni olamiz (createsuperuser bilan yaratilgan bo'lishi mumkin)
                user = users_with_email.filter(google_id__isnull=True).first()
                if not user:
                    # SQLite 'null' o'rniga ba'zan bo'sh string saqlashi mumkin
                    user = users_with_email.filter(google_id="").first()
                    
                if user:
                    user.google_id = google_id
                    user.save(update_fields=['google_id'])
                else:
                    # 3. Barcha userlar boshqa google_id larga ega. Bu mojaro!
                    messages.error(request, "Ushbu email manzili allaqachon boshqa Google akkauntiga ulangan.")
                    return redirect('users:login')

            # Agar hisob o'chirilgan bo'lsa, uni tiklaymiz!
            if not user.is_active:
                user.is_active = True
                user.save(update_fields=['is_active'])
                messages.success(request, "O'chirilgan hisobingiz qayta tiklandi va aktivlashtirildi!")
        else:
            # Yangi user yaratamiz
            safe_username = f"{email.split('@')[0]}_{str(uuid.uuid4())[:4]}"
            user = CustomUser.objects.create(
                username=safe_username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                google_id=google_id
            )
            user.set_unusable_password()
            user.save()
        
        # Tizimga kiritish va sessiyani yangilash
        print(f"DEBUG: user_type={user.user_type}, is_superuser={user.is_superuser}, is_staff={user.is_staff}")
        if user.user_type == 'student' and not user.is_superuser and not user.is_staff:
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            request.session.save() # Sessiyani majburiy saqlash
            return redirect('users:dashboard_dispatcher')
        else:
            import time
            request.session['pending_2fa_user_id'] = user.id
            request.session['pending_2fa_timestamp'] = time.time()
            request.session.save()
            return redirect('users:confirm_password')

    except Exception as e:
        # Xatoni terminalda ko'rish uchun
        print(f"\n{'='*50}\nGOOGLE LOGIN CRASH:\n{str(e)}\n{'='*50}\n")
        messages.error(request, f"Tizimga kirishda xatolik: {e}")
        return redirect('users:login')

from django.db.models import Count, Sum
from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt, AttestatsiyaTestResult
from users.models import Transaction
from django.core.cache import cache
import time

def confirm_password_view(request):
    user_id = request.session.get('pending_2fa_user_id')
    timestamp = request.session.get('pending_2fa_timestamp')
    
    if not user_id or not timestamp:
        messages.error(request, "2FA sessiyasi topilmadi. Iltimos qaytadan kiring.")
        return redirect('users:login')
        
    # Check if expired (older than 10 minutes)
    if time.time() - timestamp > 600:
        request.session.pop('pending_2fa_user_id', None)
        request.session.pop('pending_2fa_timestamp', None)
        messages.error(request, "2FA sessiyasi vaqti tugadi (10 daqiqa). Iltimos qaytadan kiring.")
        return redirect('users:login')
        
    try:
        user = CustomUser.objects.get(id=user_id)
    except CustomUser.DoesNotExist:
        messages.error(request, "Foydalanuvchi topilmadi.")
        return redirect('users:login')

    if request.method == 'POST':
        password = request.POST.get('password', '')
        
        # Rate limiting logic
        cache_key = f"2fa_attempts_{user.id}"
        attempts = cache.get(cache_key, 0)
        
        if attempts >= 5:
            messages.error(request, "Juda ko'p xato urinishlar. Iltimos birozdan so'ng qayta urinib ko'ring.")
            return render(request, 'confirm_password.html', {'user': user})
            
        if user.check_password(password):
            # Success
            cache.delete(cache_key)
            request.session.pop('pending_2fa_user_id', None)
            request.session.pop('pending_2fa_timestamp', None)
            
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            
            # Make session expire on browser close for staff roles
            if user.user_type != 'student' or user.is_superuser:
                request.session.set_expiry(0)
                
            request.session.save()
            
            response = redirect('users:dashboard_dispatcher')
            
            # Set long-lived identity cookie for staff roles
            if user.user_type != 'student' or user.is_superuser:
                from django.core.signing import dumps
                token = dumps({'user_id': user.id})
                # Max age 30 days
                response.set_cookie('staff_identity_token', token, max_age=30*86400, httponly=True, secure=request.is_secure())
                
            return response
        else:
            # Failure
            cache.set(cache_key, attempts + 1, timeout=300) # 5 minutes lockout window
            messages.error(request, "Parol noto'g'ri.")
            
    return render(request, 'confirm_password.html', {'user': user})

@login_required
def teacher_dashboard_view(request):
    # Security check
    if request.user.user_type != 'teacher' and not request.user.is_staff:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    # Ustozga biriktirilgan testlarni olish
    my_tests = AttestatsiyaTest.objects.filter(author=request.user).annotate(
        total_attempts=Count('attempts')
    ).order_by('-created_at')

    # Umumiy statistika
    total_tests_count = my_tests.count()
    active_tests_count = my_tests.filter(status='active').count()

    # Unique students who solved my tests (across all attempts)
    unique_solvers = AttestatsiyaTestAttempt.objects.filter(
        test__author=request.user,
        is_submitted=True
    ).values('student').distinct().count()

    # Total times solved (including repeat attempts)
    total_attempts_count = AttestatsiyaTestAttempt.objects.filter(
        test__author=request.user,
        is_submitted=True
    ).count()

    # New analytics — Transaction modelidan foydalanish
    total_revenue = Transaction.objects.filter(
        description__contains='Attestatsiya test sotib olindi',
    ).aggregate(total=Sum('amount'))['total'] or 0

    context = {
        'my_tests': my_tests,
        'total_tests_count': total_tests_count,
        'active_tests_count': active_tests_count,
        'unique_solvers': unique_solvers,
        'total_attempts_count': total_attempts_count,
        'total_revenue': total_revenue,
    }
    return render(request, 'teacher/dashboard.html', context)

@login_required
def teacher_test_results_view(request, test_id):
    # Ensure the test belongs to the logged-in teacher
    test = get_object_or_404(AttestatsiyaTest, id=test_id, author=request.user)

    # Get all test attempts with results for this test
    attempts = AttestatsiyaTestAttempt.objects.filter(
        test=test,
        is_submitted=True
    ).select_related('student', 'result').order_by('-result__percentage', '-completed_at')

    context = {
        'test': test,
        'attempts': attempts,
    }
    return render(request, 'teacher/test_results.html', context)

def public_teacher_profile_view(request, username):
    # Find the user and ensure they are a teacher
    teacher = get_object_or_404(CustomUser, username=username, user_type='teacher')

    # Fetch their public profile
    profile = getattr(teacher, 'teacher_profile', None)

    # Fetch only active tests created by this teacher
    teacher_tests = AttestatsiyaTest.objects.filter(
        author=teacher,
        status='active'
    ).order_by('-id')

    context = {
        'teacher': teacher,
        'profile': profile,
        'teacher_tests': teacher_tests,
    }
    return render(request, 'users/teacher_public_profile.html', context)
