from django.urls import path
from . import views

app_name = "users"

urlpatterns = [
    # Bosh sahifa
    path('', views.home_view, name='home'),
    
    # Avtorizatsiya
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Google Auth & 2FA
    path('google/login/', views.google_login, name='google_login'),
    path('google/callback/', views.google_callback, name='google_callback'),
    path('2fa/confirm-password/', views.confirm_password_view, name='confirm_password'),
    
    # Profil
    path('student/profile/', views.profile_view, name='profile'),
    path('student/profile/change-password/', views.change_password_view, name='change_password'),
    path('student/profile/delete/', views.delete_account_view, name='delete_account'),
    
    # Dashboard Dispatcher va Rollar paneli
    path('dashboard/', views.dashboard_dispatcher, name='dashboard_dispatcher'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('teacher/dashboard/', views.teacher_dashboard_view, name='teacher_dashboard'),
    path('teacher/dashboard/test/<int:test_id>/results/', views.teacher_test_results_view, name='teacher_test_results'),
    path('teacher/<str:username>/', views.public_teacher_profile_view, name='teacher_public_profile'),
]
