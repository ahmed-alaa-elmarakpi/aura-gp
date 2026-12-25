from django.urls import path
from .views import (
    DomainListView,
    ExerciseDetailView,
    ExerciseListView,
    ExerciseLogDetailView,
    ExerciseLogListCreateView,
)

app_name = "wellness"

urlpatterns = [
    path("domains/", DomainListView.as_view(), name="domain-list"),
    path("exercises/", ExerciseListView.as_view(), name="exercise-list"),
    path("exercises/<int:pk>/", ExerciseDetailView.as_view(), name="exercise-detail"),
    path("exercise-logs/", ExerciseLogListCreateView.as_view(), name="exercise-log-list"),
    path("exercise-logs/<int:pk>/", ExerciseLogDetailView.as_view(), name="exercise-log-detail"),
]
