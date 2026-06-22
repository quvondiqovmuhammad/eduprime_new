from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

def teacher_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if request.user.user_type not in ['teacher', 'admin', 'superadmin']:
            messages.error(request, "Bu sahifaga kirish ruxsati yo'q.")
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view