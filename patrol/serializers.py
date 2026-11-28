from django.utils import timezone
from rest_framework import serializers

from common.crypto import encrypt

from .models import CheckResult, DailyHealthStat, Service, Team


class TeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ["id", "name", "created_at"]


class ServiceSerializer(serializers.ModelSerializer):
    # Token 只进不出
    token = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=4096
    )
    has_token = serializers.SerializerMethodField(read_only=True)
    health_url = serializers.CharField(read_only=True)

    class Meta:
        model = Service
        fields = [
            "id",
            "name",
            "base_url",
            "health_path",
            "env",
            "team",
            "token",
            "has_token",
            "health_url",
            "token_rotated_at",
            "created_at",
        ]
        read_only_fields = ["token_rotated_at", "created_at"]

    def get_has_token(self, obj):
        return bool(obj.encrypted_token)

    def create(self, validated_data):
        token = validated_data.pop("token", "")
        service = Service(**validated_data)
        if token:
            service.encrypted_token = encrypt(token)
            service.token_rotated_at = timezone.now()
        service.save()
        return service

    def update(self, instance, validated_data):
        token = validated_data.pop("token", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if token:
            instance.encrypted_token = encrypt(token)
            instance.token_rotated_at = timezone.now()
        instance.save()
        return instance


class CheckResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = CheckResult
        fields = ["id", "service", "checked_at", "success", "status_code", "latency_ms", "error"]


class DailyHealthStatSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source="service.name", read_only=True)
    team_name = serializers.CharField(source="team.name", read_only=True)

    class Meta:
        model = DailyHealthStat
        fields = [
            "id",
            "stat_date",
            "service",
            "service_name",
            "env",
            "team",
            "team_name",
            "total",
            "success",
            "health_rate",
        ]
