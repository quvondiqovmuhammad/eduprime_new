from django.urls import path
from . import teacher_views

app_name = 'teacher'

urlpatterns = [
    path('test/create/', teacher_views.teacher_test_create_view, name='test_create'),
    path('test/<int:test_id>/edit/', teacher_views.teacher_test_edit_view, name='test_edit'),
    path('test/<int:test_id>/question/add/', teacher_views.teacher_question_create_view, name='question_create'),
    path('test/<int:test_id>/delete/', teacher_views.teacher_test_delete_view, name='test_delete'),
    path('question/<int:question_id>/delete/', teacher_views.teacher_question_delete_view, name='question_delete'),
    path('test/<int:test_id>/lesson/add/', teacher_views.teacher_lesson_create_view, name='lesson_create'),
    path('test/<int:test_id>/results/', teacher_views.teacher_test_results_view, name='test_results'),
]
