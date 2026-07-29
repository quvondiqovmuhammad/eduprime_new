from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps
from django.core.exceptions import PermissionDenied

def admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if request.user.user_type != 'admin' and not request.user.is_superuser:
            messages.error(request, "Bu sahifaga kirish huquqingiz yo'q (Faqat Admin/Dasturchi).")
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def superuser_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_superuser:
            messages.error(request, "Bu sahifaga kirish huquqingiz yo'q (Faqat Tizim egasi).")
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def student_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and getattr(request.user, 'user_type', '') == 'student':
            return view_func(request, *args, **kwargs)
        raise PermissionDenied("Siz o'quvchi emassiz. Bu sahifaga kirish taqiqlangan.")
    return _wrapped_view

def teacher_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and getattr(request.user, 'user_type', '') == 'teacher':
            return view_func(request, *args, **kwargs)
        raise PermissionDenied("Siz o'qituvchi emassiz. Bu sahifaga kirish taqiqlangan.")
    return _wrapped_view

def onboarding_required(view_func):
    """
    Checks if user is authenticated and has completed onboarding.
    If authenticated but not onboarded, redirects to role selection.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated:
            if not getattr(request.user, 'is_onboarded', False):
                return redirect('users:role_selection')
        return view_func(request, *args, **kwargs)
    return _wrapped_view
