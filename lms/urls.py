from django.urls import path
from . import views

app_name = 'lms'

urlpatterns = [
    path('teacher/dashboard/', views.teacher_dashboard_view, name='teacher_dashboard'),
    path('teacher/profile/', views.teacher_profile_view, name='teacher_profile'),
    path('teacher/wallet/', views.teacher_wallet_view, name='teacher_wallet'),
    path('teacher/test/create/', views.teacher_create_test_view, name='create_test'),
    path('teacher/test/<int:test_id>/choose-method/', views.teacher_choose_method_view, name='choose_method'),
    path('developer/users/', views.developer_users_view, name='developer_users'),
    path('teacher/test/<int:test_id>/questions/', views.teacher_add_questions_view, name='add_questions'),
    path('teacher/test/<int:test_id>/edit/', views.teacher_edit_test_view, name='edit_test'),
    path('teacher/test/<int:test_id>/delete/', views.teacher_delete_test_view, name='delete_test'),
    path('teacher/test/<int:test_id>/upload-word/', views.teacher_upload_word_view, name='upload_word'),
    path('test/<int:test_id>/buy/', views.buy_test_view, name='buy_test'),
    path('test/<int:test_id>/take/', views.student_take_test_view, name='take_test'),
    path('test/<int:test_id>/submit/', views.student_submit_test_view, name='submit_test'),
    path('student/dashboard/', views.student_dashboard_view, name='student_dashboard'),
    path('result/<int:result_id>/', views.student_test_result_view, name='test_result'),
    path('result/<int:result_id>/certificate/', views.download_certificate_view, name='download_certificate'),
]
