from django.urls import path
from . import views

app_name = 'dtm'

urlpatterns = [
    path('dashboard/', views.dtm_dashboard, name='dashboard'),
]
