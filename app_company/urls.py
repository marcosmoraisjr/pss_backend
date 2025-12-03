# app_company/urls.py
from django.urls import path
from . import views

app_name = 'app_company'

urlpatterns = [
    path('new/', views.company_create, name='company_create'),
    path('<uuid:pk>/', views.company_detail, name='company_detail'),
    path('<uuid:pk>/logo/', views.company_logo, name='company_logo'),
]
