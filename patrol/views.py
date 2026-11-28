from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import CheckResult, DailyHealthStat, Service, Team
from .probes import perform_check
from .serializers import (
    CheckResultSerializer,
    DailyHealthStatSerializer,
    ServiceSerializer,
    TeamSerializer,
)


class TeamViewSet(viewsets.ModelViewSet):
    queryset = Team.objects.all()
    serializer_class = TeamSerializer


class ServiceViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceSerializer

    def get_queryset(self):
        queryset = Service.objects.select_related("team").all()
        env = self.request.query_params.get("env")
        team = self.request.query_params.get("team")
        keyword = self.request.query_params.get("keyword")
        if env:
            queryset = queryset.filter(env=env)
        if team:
            queryset = queryset.filter(team_id=team)
        if keyword:
            queryset = queryset.filter(name__icontains=keyword)
        return queryset

    @action(detail=True, methods=["post", "get"])
    def check(self, request, pk=None):
        """按需触发一次健康检查：请求指定路径并判断状态码，结果落库。"""
        service = self.get_object()
        try:
            timeout = float(request.query_params.get("timeout", 5))
        except (TypeError, ValueError):
            timeout = 5.0
        timeout = min(max(timeout, 0.5), 15.0)

        result = perform_check(service, timeout=timeout)
        data = CheckResultSerializer(result).data
        data["health_url"] = service.health_url
        return Response(data)

    @action(detail=True, methods=["get"])
    def results(self, request, pk=None):
        """查看该服务的历史巡检记录。"""
        service = self.get_object()
        queryset = CheckResult.objects.filter(service=service).order_by("-checked_at")
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(CheckResultSerializer(page, many=True).data)
        return Response(CheckResultSerializer(queryset, many=True).data)


class DailyHealthStatViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DailyHealthStatSerializer

    def get_queryset(self):
        queryset = DailyHealthStat.objects.select_related("service", "team").all()
        stat_date = self.request.query_params.get("stat_date")
        env = self.request.query_params.get("env")
        team = self.request.query_params.get("team")
        if stat_date:
            queryset = queryset.filter(stat_date=stat_date)
        if env:
            queryset = queryset.filter(env=env)
        if team:
            queryset = queryset.filter(team_id=team)
        return queryset
