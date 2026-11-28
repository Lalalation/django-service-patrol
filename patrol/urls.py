from rest_framework.routers import DefaultRouter

from .views import DailyHealthStatViewSet, ServiceViewSet, TeamViewSet

router = DefaultRouter()
router.register("teams", TeamViewSet, basename="team")
router.register("services", ServiceViewSet, basename="service")
router.register("health-stats", DailyHealthStatViewSet, basename="health-stat")

urlpatterns = router.urls
