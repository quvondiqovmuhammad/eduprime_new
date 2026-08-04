from django.urls import path
from . import views

app_name = 'boshqaruv'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('foydalanuvchilar/', views.user_list, name='user_list'),
    path('foydalanuvchilar/<int:user_id>/', views.user_detail, name='user_detail'),
    path('foydalanuvchilar/<int:user_id>/tahrirlash/', views.user_edit, name='user_edit'),
    path('foydalanuvchilar/<int:user_id>/ochirish/', views.user_delete, name='user_delete'),
    path('ustoz-ruxsatlari/', views.teacher_permissions, name='teacher_permissions'),
    path('ustoz-ruxsatlari/berish/', views.grant_permission, name='grant_permission'),
    path('ustoz-ruxsatlari/<int:permission_id>/bekor/', views.revoke_permission, name='revoke_permission'),
    path('moliya/umumiy/', views.finance_overview, name='finance'),
    path('moliya/', views.finance_search_view, name='finance_search'),
    path('moliya/<int:user_id>/deposit/', views.finance_deposit_view, name='finance_deposit'),
    path('moliya/<int:user_id>/withdraw/', views.finance_withdraw_view, name='finance_withdraw'),
    path('xaridlar/', views.purchases_view, name='purchases'),
    path('urinishlar/', views.attempts_view, name='attempts'),
    path('test/<int:test_id>/reyting/', views.test_leaderboard_view, name='test_leaderboard'),
    path('adminlar/', views.admin_management, name='admin_management'),
    path('adminlar/<int:user_id>/tavsif/', views.promote_to_admin, name='promote_to_admin'),
    path('adminlar/<int:user_id>/tushir/', views.demote_admin, name='demote_admin'),
    
    path('fan/<str:exam_type>/', views.exam_analytics, name='exam_analytics'),
    path('fan/<str:exam_type>/ustozlar/', views.exam_teachers, name='exam_teachers'),
    path('fan/<str:exam_type>/ustozlar/biriktirish/', views.attach_exam_teacher, name='attach_exam_teacher'),
    path('fan/<str:exam_type>/ustozlar/<int:user_id>/olib-tashlash/', views.remove_exam_teacher, name='remove_exam_teacher'),
    path('fan/<str:exam_type>/chart-data/', views.exam_chart_data, name='exam_chart_data'),
]
