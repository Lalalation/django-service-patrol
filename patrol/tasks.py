"""方案 C 的 Celery 周期任务。"""
import logging
import secrets
from datetime import date, timedelta
from decimal import Decimal

from celery import shared_task
from django.db.models import Count, Q
from django.utils import timezone

from common.crypto import encrypt

from .models import CheckResult, DailyHealthStat, Service
from .probes import perform_check

logger = logging.getLogger(__name__)

ROTATE_INTERVAL_HOURS = 8


@shared_task
def rotate_service_tokens(force: bool = False) -> int:
    """每 8 小时随机重置一次巡检 Token 并加密落库。"""
    now = timezone.now()
    if force:
        queryset = Service.objects.all()
    else:
        stale_before = now - timedelta(hours=ROTATE_INTERVAL_HOURS)
        queryset = Service.objects.filter(
            Q(token_rotated_at__isnull=True) | Q(token_rotated_at__lte=stale_before)
        )

    rotated = 0
    for service in queryset.iterator():
        service.encrypted_token = encrypt(secrets.token_urlsafe(32))
        service.token_rotated_at = now
        service.save(update_fields=["encrypted_token", "token_rotated_at"])
        rotated += 1

    logger.info("巡检 Token 重置完成，重置数量=%s", rotated)
    return rotated


@shared_task
def patrol_all_services(timeout: float = 5.0) -> int:
    """全量巡检一次。定时执行，保证健康率统计有持续的数据来源。"""
    services = Service.objects.all()
    checked = 0
    for service in services.iterator():
        perform_check(service, timeout=timeout)
        checked += 1
    logger.info("全量巡检完成，巡检数量=%s", checked)
    return checked


@shared_task
def daily_health_stats(stat_date: str | None = None) -> int:
    """每天 00:00 按 环境 × 团队 统计各服务近 24 小时健康率。

    口径：以任务执行时刻为终点，向前回溯 24 小时。
    """
    now = timezone.now()
    since = now - timedelta(hours=24)
    day = timezone.localdate()
    if stat_date:
        day = date.fromisoformat(stat_date)

    rows = (
        CheckResult.objects.filter(checked_at__gte=since)
        .values("service_id", "service__env", "service__team_id")
        .annotate(
            total=Count("id"),
            success_count=Count("id", filter=Q(success=True)),
        )
        .order_by()
    )

    written = 0
    for row in rows:
        total = row["total"] or 0
        success_count = row["success_count"] or 0
        rate = (
            (Decimal(success_count) / Decimal(total)).quantize(Decimal("0.0001"))
            if total
            else Decimal("0.0000")
        )
        DailyHealthStat.objects.update_or_create(
            stat_date=day,
            service_id=row["service_id"],
            defaults={
                "env": row["service__env"],
                "team_id": row["service__team_id"],
                "total": total,
                "success": success_count,
                "health_rate": rate,
            },
        )
        written += 1

    logger.info("健康率统计完成，日期=%s，写入行数=%s", day, written)
    return written
