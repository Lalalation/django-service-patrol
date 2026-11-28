from django.apps import AppConfig


class PatrolConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "patrol"
    verbose_name = "内网服务健康巡检"
