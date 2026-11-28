"""HTTP 健康检查：带超时，结果落库为 CheckResult。"""
import logging
import time

import requests

from common.crypto import decrypt

from .models import CheckResult, Service

logger = logging.getLogger(__name__)


def perform_check(service: Service, timeout: float = 5.0) -> CheckResult:
    """对服务发起一次健康检查并写入明细，任何异常都不会向上抛出。"""
    headers = {}
    try:
        headers["X-Patrol-Token"] = decrypt(service.encrypted_token)
    except ValueError:
        # Token 解密失败不应阻塞巡检，只是本次请求不带 Token
        logger.warning("服务 %s 的巡检 Token 解密失败，本次不带 Token 请求", service.id)

    started = time.perf_counter()
    status_code = None
    success = False
    error = ""

    try:
        response = requests.get(service.health_url, headers=headers, timeout=timeout)
        status_code = response.status_code
        success = 200 <= status_code < 300
        if not success:
            error = f"unexpected_status_code: {status_code}"
    except requests.Timeout:
        error = "timeout"
    except requests.RequestException as exc:
        error = f"{type(exc).__name__}: {exc}"[:255]

    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    return CheckResult.objects.create(
        service=service,
        success=success,
        status_code=status_code,
        latency_ms=latency_ms,
        error=error[:255],
    )
