import requests
import uuid
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib import messages

from .models import CustomUser

def home_view(request):
    # Tizimga kirganlar uchun ham, kirmaganlar uchun ham bosh sahifa ochiladi
    return render(request, 'home.html')

def login_view(request):
    if request.method == 'POST' and 'email' in request.POST:
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        
        try:
            user = CustomUser.objects.get(email=email)
            if user.check_password(password):
                login(request, user)
                return redirect('users:home')
            else:
                messages.error(request, "Email yoki parol noto'g'ri.")
        except CustomUser.DoesNotExist:
            messages.error(request, "Email yoki parol noto'g'ri.")
            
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
    return render(request, 'student/profile.html', context)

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
    
    if user.user_type == 'student':
        return redirect('users:student_dashboard')
    elif user.user_type == 'teacher':
        # Vaqtincha, o'qituvchi appi yaratilguncha profile ga qaytaramiz
        return redirect('users:profile') 
    elif user.user_type in ['admin', 'finance'] or user.is_superuser:
        return redirect('boshqaruv:dashboard')
        
    return redirect('users:home')

from attestatsiya.models import AttestatsiyaTestAttempt, AttestatsiyaTestResult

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

        # Avval email orqali qidiramiz
        user = CustomUser.objects.filter(email=email).first()

        if user:
            # 1-YANGILANISH: Agar hisob o'chirilgan bo'lsa, uni tiklaymiz!
            if not user.is_active:
                user.is_active = True
                messages.success(request, "O'chirilgan hisobingiz qayta tiklandi va aktivlashtirildi!")
                
            # Agar google_id ulanmagan bo'lsa, ulab qo'yamiz
            if not user.google_id:
                user.google_id = google_id
            user.save()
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
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        request.session.save() # Sessiyani majburiy saqlash
        return redirect('users:home')

    except Exception as e:
        # Xatoni terminalda ko'rish uchun
        print(f"\n{'='*50}\nGOOGLE LOGIN CRASH:\n{str(e)}\n{'='*50}\n")
        messages.error(request, f"Tizimga kirishda xatolik: {e}")
        return redirect('users:login')

from django.db.models import Count, Sum
from attestatsiya.models import AttestatsiyaTest, AttestatsiyaTestAttempt, AttestatsiyaTestResult
from users.models import Transaction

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
    total_students_count = AttestatsiyaTestAttempt.objects.filter(
        test__author=request.user,
        is_submitted=True
    ).values('student').distinct().count()

    # New analytics — Transaction modelidan foydalanish
    active_tests_count = my_tests.filter(status='active').count()
    total_students = Transaction.objects.filter(
        description__contains='Attestatsiya test sotib olindi',
    ).count()
    total_revenue = Transaction.objects.filter(
        description__contains='Attestatsiya test sotib olindi',
    ).aggregate(total=Sum('amount'))['total'] or 0

    context = {
        'my_tests': my_tests,
        'total_tests_count': total_tests_count,
        'total_students_count': total_students_count,
        'active_tests_count': active_tests_count,
        'total_students': total_students,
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
