# app_audit/utils.py
from django.apps import apps

def get_all_historical_models():
    """
    Retorna todos os models históricos registrados
    pelo django-simple-history.
    """
    historical_models = []

    for model in apps.get_models():
        if model.__name__.startswith("Historical"):
            historical_models.append(model)

    return historical_models
