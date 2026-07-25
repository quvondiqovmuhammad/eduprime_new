from django.urls import path
from . import views

app_name = 'attestatsiya'

urlpatterns = [
    path('', views.test_list_view, name='test_list'),
    path('<int:test_id>/', views.test_detail_view, name='test_detail'),
    path('<int:test_id>/purchase/', views.purchase_test_view, name='purchase_test'),
    path('<int:test_id>/take/', views.take_test_view, name='take_test'),
    path('result/<int:result_id>/', views.result_detail_view, name='result_detail'),
    
    # Teacher specific URLs
    path('teacher/test/create/', views.teacher_test_create_view, name='teacher_test_create'),
    path('teacher/test/<int:test_id>/edit/', views.teacher_test_edit_view, name='teacher_test_edit'),
    path('teacher/test/<int:test_id>/question/add/', views.teacher_question_create_view, name='teacher_question_create'),
    path('teacher/test/<int:test_id>/delete/', views.teacher_test_delete_view, name='teacher_test_delete'),
    path('teacher/question/<int:question_id>/delete/', views.teacher_question_delete_view, name='teacher_question_delete'),
    path('teacher/test/<int:test_id>/lesson/add/', views.teacher_lesson_create_view, name='teacher_lesson_create'),
    path('teacher/test/<int:test_id>/results/', views.teacher_test_results_view, name='teacher_test_results'),
]
