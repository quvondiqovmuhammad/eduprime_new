from django.urls import path
from . import views

app_name = 'umumiy'

urlpatterns = [
    path('dashboard/', views.umumiy_dashboard, name='dashboard'),
]
