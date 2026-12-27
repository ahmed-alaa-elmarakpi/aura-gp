from django.urls import path
from .views import MoodLogDetailView, MoodLogListCreateView, MoodTrendView

app_name = "mood"

urlpatterns = [
    path("logs/", MoodLogListCreateView.as_view(), name="log-list"),
    path("logs/<int:pk>/", MoodLogDetailView.as_view(), name="log-detail"),
    path("trends/", MoodTrendView.as_view(), name="trends"),
]
