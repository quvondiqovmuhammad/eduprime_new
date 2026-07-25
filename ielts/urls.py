from django.urls import path
from . import views

app_name = 'ielts'

urlpatterns = [
    path('dashboard/', views.ielts_dashboard, name='dashboard'),
]
