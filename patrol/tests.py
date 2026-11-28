from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from .models import CheckResult, DailyHealthStat, Service, Team
from .tasks import daily_health_stats, rotate_service_tokens


class PatrolTaskTest(TestCase):
    def setUp(self):
        self.team = Team.objects.create(name="订单团队")
        self.service = Service.objects.create(
            name="order-api",
            base_url="http://127.0.0.1:8000",
            health_path="/api/health/",
            env="prod",
            team=self.team,
        )

    def test_rotate_token_encrypts(self):
        self.assertEqual(rotate_service_tokens(), 1)
        self.service.refresh_from_db()
        self.assertTrue(self.service.encrypted_token)
        self.assertIsNotNone(self.service.token_rotated_at)

    def test_health_rate_calculation_and_idempotency(self):
        # 3 次成功 + 1 次失败 -> 健康率 0.75
        for _ in range(3):
            CheckResult.objects.create(service=self.service, success=True, status_code=200)
        CheckResult.objects.create(service=self.service, success=False, status_code=500)

        daily_health_stats(stat_date="2026-01-01")
        daily_health_stats(stat_date="2026-01-01")

        stats = DailyHealthStat.objects.filter(stat_date="2026-01-01")
        self.assertEqual(stats.count(), 1)
        stat = stats.first()
        self.assertEqual(stat.total, 4)
        self.assertEqual(stat.success, 3)
        self.assertEqual(stat.health_rate, Decimal("0.7500"))

    def test_zero_total_does_not_raise(self):
        # 没有任何巡检记录时，统计任务不应因除零报错
        written = daily_health_stats(stat_date="2026-01-02")
        self.assertEqual(written, 0)
        self.assertEqual(DailyHealthStat.objects.filter(stat_date="2026-01-02").count(), 0)

    def test_check_result_default_checked_at(self):
        result = CheckResult.objects.create(service=self.service, success=True)
        self.assertLessEqual(result.checked_at, timezone.now())
