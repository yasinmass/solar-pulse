from django.urls import path
from .views import signup, dashboard_api, receive_data
from .defect_detection import detect_defects, get_detection_history

from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("data/", receive_data),
    path("signup/", signup),
    path("dashboard/", dashboard_api),

    path("detect-defects/", detect_defects, name="detect_defects"),
    path("detection-history/", get_detection_history, name="detection_history"),

    path("login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]
