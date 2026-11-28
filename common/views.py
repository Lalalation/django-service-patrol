"""公共视图：接口索引与健康检查。"""
from django.http import JsonResponse


def api_index(request):
    return JsonResponse(
        {
            "project": "企业内网服务健康巡检系统（Django 笔试题方案 C）",
            "teams": "/api/teams/",
            "services": "/api/services/",
            "按需巡检": "/api/services/{id}/check/",
            "巡检记录": "/api/services/{id}/results/",
            "统计查询": "/api/health-stats/",
        }
    )


def health(request):
    return JsonResponse({"status": "ok"})
