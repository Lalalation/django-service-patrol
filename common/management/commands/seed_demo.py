"""生成演示数据，方便本地把接口跑起来。

用法：
    python manage.py seed_demo
    python manage.py seed_demo --skip-stats   # 不立即执行统计任务
"""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from common.crypto import encrypt
from patrol.models import CheckResult, Service, Team
from patrol.tasks import daily_health_stats


class Command(BaseCommand):
    help = "生成方案 C 的演示数据"

    def add_arguments(self, parser):
        parser.add_argument("--skip-stats", action="store_true", help="不立即执行统计任务")

    def handle(self, *args, **options):
        random.seed(42)
        now = timezone.now()

        team_order = Team.objects.get_or_create(name="订单团队")[0]
        team_pay = Team.objects.get_or_create(name="支付团队")[0]

        service_seed = [
            ("order-api", "http://127.0.0.1:8000", "/api/health/", "prod", team_order),
            ("pay-api", "http://127.0.0.1:8000", "/api/health/", "test", team_pay),
            ("order-job", "http://127.0.0.1:8001", "/health", "dev", team_order),
        ]
        for name, base_url, path, env, team in service_seed:
            service, created = Service.objects.get_or_create(
                name=name,
                env=env,
                defaults={
                    "base_url": base_url,
                    "health_path": path,
                    "team": team,
                    "encrypted_token": encrypt(f"token-{name}"),
                    "token_rotated_at": now - timedelta(hours=random.randint(1, 7)),
                },
            )
            if created or not service.results.exists():
                for i in range(12):
                    CheckResult.objects.create(
                        service=service,
                        checked_at=now - timedelta(hours=i * 2),
                        success=random.random() > 0.2,
                        status_code=200 if random.random() > 0.2 else 500,
                        latency_ms=round(random.uniform(5, 80), 2),
                    )

        if not options["skip_stats"]:
            daily_health_stats()

        self.stdout.write(self.style.SUCCESS("演示数据生成完成"))
        self.stdout.write("  /api/            查看接口索引")
        self.stdout.write("  /api/services/   服务列表")
