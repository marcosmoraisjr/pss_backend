# app_company/serializers.py
from rest_framework import serializers
from app_company.models import Company  # ajuste o import se o modelo tiver outro nome

class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        # liste explicitamente os campos que quer expor
        fields = '__all__'
        read_only_fields = ["id", "created_at"]