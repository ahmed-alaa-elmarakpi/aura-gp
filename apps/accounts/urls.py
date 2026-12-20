from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AssessmentView,
    ChangePasswordView,
    LoginView,
    LogoutView,
    MeView,
    ProfileView,
    RefreshView,
    SignUpView,
    TrustedContactViewSet,
)

app_name = "accounts"

router = DefaultRouter()
router.include_root_view = False
router.register("trusted-contacts", TrustedContactViewSet, basename="trusted-contact")

urlpatterns = [
    path("auth/signup/", SignUpView.as_view(), name="signup"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/token/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("auth/change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("me/", MeView.as_view(), name="me"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("assessments/", AssessmentView.as_view(), name="assessments"),
    path("", include(router.urls)),
]
