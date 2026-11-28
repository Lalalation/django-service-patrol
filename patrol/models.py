"""方案 C：企业内网服务健康巡检系统的数据模型。

层级关系：Team 1—N Service（env 作为 Service 上的枚举字段）
额外补充 CheckResult：题目要求统计「近 24 小时健康率」，
必须有巡检明细表承载每次检查结果，否则统计没有数据来源。
"""
from django.db import models
from django.utils import timezone


class Team(models.Model):
    name = models.CharField("团队名称", max_length=64, unique=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "负责团队"
        verbose_name_plural = "负责团队"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Service(models.Model):
    ENV_CHOICES = [("dev", "dev"), ("test", "test"), ("prod", "prod")]

    name = models.CharField("服务名称", max_length=64)
    base_url = models.URLField("服务地址", max_length=512)
    health_path = models.CharField("健康检查路径", max_length=255, default="/health")
    env = models.CharField("所属环境", max_length=8, choices=ENV_CHOICES, default="dev")
    team = models.ForeignKey(
        Team, on_delete=models.PROTECT, related_name="services", verbose_name="负责团队"
    )
    # 只存密文，任何接口与日志都不得输出
    encrypted_token = models.TextField("加密后的巡检 Token", blank=True, default="")
    token_rotated_at = models.DateTimeField("Token 最近重置时间", null=True, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "内网服务"
        verbose_name_plural = "内网服务"
        ordering = ["id"]
        unique_together = [("name", "env")]
        indexes = [models.Index(fields=["team", "env"])]

    def __str__(self):
        return f"{self.name}[{self.env}]"

    @property
    def health_url(self) -> str:
        return f"{self.base_url.rstrip('/')}/{self.health_path.lstrip('/')}"


class CheckResult(models.Model):
    """每次巡检结果明细，是健康率统计的数据来源。"""

    service = models.ForeignKey(
        Service, on_delete=models.CASCADE, related_name="results", verbose_name="服务"
    )
    checked_at = models.DateTimeField("巡检时间", default=timezone.now)
    success = models.BooleanField("是否成功", default=False)
    status_code = models.PositiveIntegerField("HTTP 状态码", null=True, blank=True)
    latency_ms = models.FloatField("耗时(ms)", null=True, blank=True)
    error = models.CharField("错误信息", max_length=255, blank=True, default="")

    class Meta:
        verbose_name = "巡检记录"
        verbose_name_plural = "巡检记录"
        ordering = ["-checked_at"]
        indexes = [models.Index(fields=["service", "checked_at"])]

    def __str__(self):
        return f"{self.service_id}@{self.checked_at} success={self.success}"


class DailyHealthStat(models.Model):
    """每天 00:00 按 环境 × 团队 维度落库的服务健康率。"""

    stat_date = models.DateField("统计日期")
    service = models.ForeignKey(
        Service, on_delete=models.CASCADE, related_name="health_stats", verbose_name="服务"
    )
    # 冗余环境与团队，便于直接按维度查询与聚合
    env = models.CharField("所属环境", max_length=8)
    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="health_stats", verbose_name="负责团队"
    )
    total = models.PositiveIntegerField("巡检总次数", default=0)
    success = models.PositiveIntegerField("巡检成功次数", default=0)
    health_rate = models.DecimalField(
        "健康率", max_digits=6, decimal_places=4, default=0
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "服务健康率统计"
        verbose_name_plural = "服务健康率统计"
        ordering = ["-stat_date", "team_id", "service_id"]
        unique_together = [("stat_date", "service")]
        indexes = [models.Index(fields=["stat_date", "team", "env"])]

    def __str__(self):
        return f"{self.stat_date} {self.service} rate={self.health_rate}"
