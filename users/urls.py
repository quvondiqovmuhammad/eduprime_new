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
    
    # New Admin Dashboards
    path('admin-panel/', views.admin_dashboard_view, name='admin_dashboard'),
    path('superadmin/', views.superadmin_dashboard_view, name='superadmin_dashboard'),
    path('superadmin/users/', views.superadmin_users_list, name='superadmin_users_list'),
    path('superadmin/users/<int:user_id>/edit/', views.superadmin_user_edit, name='superadmin_user_edit'),
    path('superadmin/users/<int:user_id>/delete/', views.superadmin_user_delete, name='superadmin_user_delete'),
    path('superadmin/users/<int:user_id>/balance/', views.superadmin_manage_balance, name='superadmin_manage_balance'),
    path('superadmin/transactions/', views.superadmin_transactions_list, name='superadmin_transactions_list'),
    path('superadmin/subjects/', views.superadmin_subjects_list, name='superadmin_subjects_list'),
    path('superadmin/subjects/<str:subject_code>/tests/', views.superadmin_subject_tests, name='superadmin_subject_tests'),
    path('superadmin/tests/<int:test_id>/edit/', views.superadmin_test_edit, name='superadmin_test_edit'),
    path('superadmin/questions/<int:question_id>/edit/', views.superadmin_question_edit, name='superadmin_question_edit'),

    # Role-specific panels
    path('superadmin/students/', views.superadmin_students_list, name='superadmin_students_list'),
    path('superadmin/teachers/', views.superadmin_teachers_list, name='superadmin_teachers_list'),
    path('superadmin/managers/', views.superadmin_managers_list, name='superadmin_managers_list'),
    path('superadmin/finance-staff/', views.superadmin_finance_list, name='superadmin_finance_list'),
]
