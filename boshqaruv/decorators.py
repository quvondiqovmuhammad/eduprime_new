from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def admin_required(view_func):
    """Admin (user_type='admin') YOKI haqiqiy Django superuser (is_superuser=True) kira oladi."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:login')
        if request.user.is_superuser or request.user.user_type == 'admin':
            return view_func(request, *args, **kwargs)
        messages.error(request, "Bu sahifaga kirish huquqingiz yo'q.")
        return redirect('users:login')
    return wrapper


def superuser_required(view_func):
    """FAQAT haqiqiy Django superuser (is_superuser=True)."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_superuser:
            messages.error(request, "Bu amal faqat superuser uchun.")
            return redirect('boshqaruv:dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def finance_access_required(view_func):
    """Allows finance role, admin role, or real superuser."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:login')
        if request.user.is_superuser or request.user.user_type in ['admin', 'finance']:
            return view_func(request, *args, **kwargs)
        messages.error(request, "Bu bo'limga kirish huquqingiz yo'q.")
        return redirect('users:login')
    return wrapper