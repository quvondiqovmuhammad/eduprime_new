from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('boshlash/', views.test_selection_view, name='test_selection'),
]