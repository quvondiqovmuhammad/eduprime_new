from django.urls import path
from . import views

app_name = 'sat'

urlpatterns = [
    path('dashboard/', views.sat_dashboard, name='dashboard'),
]
