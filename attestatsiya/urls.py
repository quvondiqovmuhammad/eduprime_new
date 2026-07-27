from django.urls import path, include

app_name = 'attestatsiya'

urlpatterns = [
    path('student/', include('attestatsiya.student_urls', namespace='student')),
    path('teacher/', include('attestatsiya.teacher_urls', namespace='teacher')),
]
