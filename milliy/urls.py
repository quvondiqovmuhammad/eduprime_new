from django.urls import path
from . import views

app_name = 'milliy'

urlpatterns = [
    path('dashboard/', views.milliy_dashboard, name='dashboard'),
]
