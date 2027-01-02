from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from common.pagination import StandardResultsPagination
from . import selectors, services
from .serializers import (
    ExerciseFilterSerializer,
    ExerciseLogCreateSerializer,
    ExerciseLogFilterSerializer,
    ExerciseLogRatingSerializer,
    UserExerciseLogSerializer,
    WellnessDomainSerializer,
    WellnessExerciseDetailSerializer,
    WellnessExerciseSerializer,
)


class DomainListView(APIView):

    def get(self, request):
        domains = selectors.list_domains()
        return Response(WellnessDomainSerializer(domains, many=True).data)


class ExerciseListView(APIView):

    def get(self, request):
        filters = ExerciseFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        exercises = selectors.list_exercises(
            domain_id=filters.validated_data.get("domain"),
            category=filters.validated_data.get("category"),
        )
        return Response(WellnessExerciseSerializer(exercises, many=True).data)


class ExerciseDetailView(APIView):

    def get(self, request, pk):
        exercise = selectors.get_exercise(pk)
        return Response(WellnessExerciseDetailSerializer(exercise).data)

class ExerciseLogListCreateView(APIView):
    """
    GET  /wellness/exercise-logs/   the user's history, paginated
         ?exercise=<id>&date_from=YYYY-MM-DD&date_to=YYYY-MM-DD&page=1&page_size=20
    POST /wellness/exercise-logs/   record a completed exercise
    """

    def get(self, request):
        filters = ExerciseLogFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        logs = selectors.list_user_logs(
            request.user,
            exercise_id=filters.validated_data.get("exercise"),
            date_from=filters.validated_data.get("date_from"),
            date_to=filters.validated_data.get("date_to"),
            tz=filters.validated_data.get("timezone"),
        )
        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(logs, request, view=self)
        return paginator.get_paginated_response(
            UserExerciseLogSerializer(page, many=True).data
        )

    def post(self, request):
        serializer = ExerciseLogCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        log = services.log_exercise_completion(
            user=request.user,
            exercise=serializer.validated_data["exercise"],
            completed_at=serializer.validated_data.get("completed_at"),
            rating=serializer.validated_data.get("post_exercise_rating"),
        )
        return Response(
            UserExerciseLogSerializer(log).data, status=status.HTTP_201_CREATED
        )


class ExerciseLogDetailView(APIView):
    """PATCH /wellness/exercise-logs/<id>/: set or change the post-exercise rating."""

    def patch(self, request, pk):
        log = selectors.get_user_log(request.user, pk)
        serializer = ExerciseLogRatingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        log = services.set_log_rating(
            log=log, rating=serializer.validated_data["post_exercise_rating"]
        )
        return Response(UserExerciseLogSerializer(log).data)
