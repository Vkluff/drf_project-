from rest_framework import serializers
from .models import Country, Status

class CountrySerializer(serializers.ModelSerializer):

    # Override these fields to ensure they are returned as standard JSON floats and handle null values
    estimated_gdp = serializers.DecimalField(max_digits=20, decimal_places=2, allow_null=True)
    exchange_rate = serializers.DecimalField(max_digits=20, decimal_places=6, allow_null=True)

    last_refreshed_at = serializers.DateTimeField(format="%Y-%m-%dT%H:%M:%SZ", read_only=True)

    class Meta:
        model = Country
        fields = '__all__'


class StatusSerializer(serializers.ModelSerializer):
    last_refreshed_at = serializers.DateTimeField(source='last_updated_at', format="%Y-%m-%dT%H:%M:%SZ")
    
    class Meta:
        model = Status
        fields = ['total_countries', 'last_refreshed_at']
