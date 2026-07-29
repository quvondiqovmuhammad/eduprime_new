from django.urls import path
from . import student_views

app_name = 'attestatsiya'

urlpatterns = [
    path('available-tests/', student_views.available_tests_view, name='available_tests'),
    path('test/<int:test_id>/purchase/', student_views.test_purchase_view, name='test_purchase'),
    path('test/<int:test_id>/take/', student_views.take_test_view, name='take_test'),
    path('test/submit/', student_views.submit_test_view, name='submit_test'),
    path('test-result/<int:attempt_id>/', student_views.test_result_view, name='test_result'),
    path('results/', student_views.student_history_view, name='results'),
    path('history/', student_views.student_history_view, name='history'),
    path('test/<int:test_id>/lesson/', student_views.student_lesson_view, name='lesson'),
]
