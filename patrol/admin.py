from django.contrib import admin

from .models import CheckResult, DailyHealthStat, Service, Team


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "created_at"]


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "env", "team", "base_url", "token_rotated_at"]
    list_filter = ["env", "team"]
    search_fields = ["name", "base_url"]
    exclude = ["encrypted_token"]


@admin.register(CheckResult)
class CheckResultAdmin(admin.ModelAdmin):
    list_display = ["id", "service", "checked_at", "success", "status_code", "latency_ms"]
    list_filter = ["success"]


@admin.register(DailyHealthStat)
class DailyHealthStatAdmin(admin.ModelAdmin):
    list_display = ["id", "stat_date", "service", "env", "team", "total", "success", "health_rate"]
    list_filter = ["stat_date", "env", "team"]
