# app_users/admin.py
"""
Admin seguro para User e Group.
Desregistra registros pré-existentes (caso exista) antes de registrar o admin customizado,
evitando AlreadyRegistered errors durante o autoreload do Django.
"""

from django.contrib import admin

