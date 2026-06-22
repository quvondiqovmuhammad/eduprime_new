from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/delete/', views.delete_account_view, name='delete_account'),
    path('logout/', views.logout_view, name='logout'),
    path('courses/', views.courses_view, name='courses'),
    path('courses/<str:subject_code>/', views.subject_tests_view, name='subject_tests'),
    path('top-up/', views.topup_view, name='topup'),
    path('wallet/', views.wallet_dashboard_view, name='wallet_dashboard'),
    path('finance/', views.finance_dashboard_view, name='finance_dashboard'),
    path('change-password/', views.change_password_view, name='change_password'),
    path('finance/profile/', views.finance_profile_view, name='finance_profile'),
    path('google/login/', views.google_login, name='google_login'),
    path('google/callback/', views.google_callback, name='google_callback'),
]
