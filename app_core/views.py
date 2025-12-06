# app_core/views.py
from rest_framework import viewsets
from rest_framework.permissions import IsAdminUser  # ajuste conforme quiser
from rest_framework.response import Response as DRFResponse
from django.http import HttpResponse, JsonResponse

