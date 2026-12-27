from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from common.pagination import StandardResultsPagination
from . import selectors, services
from .serializers import (
    MoodLogFilterSerializer,
    MoodLogSerializer,
    MoodLogWriteSerializer,
    MoodTrendQuerySerializer,
)


class MoodLogListCreateView(APIView):
    """
    GET  /mood/logs/   the user's check-ins, newest first, paginated
         ?date_from=YYYY-MM-DD&date_to=YYYY-MM-DD&tz_offset=<minutes>&page=1&page_size=20
    POST /mood/logs/   record a check-in
    """

    def get(self, request):
        filters = MoodLogFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        logs = selectors.list_user_mood_logs(
            request.user,
            date_from=filters.validated_data.get("date_from"),
            date_to=filters.validated_data.get("date_to"),
            tz_offset=filters.validated_data["tz_offset"],
        )
        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(logs, request, view=self)
        return paginator.get_paginated_response(MoodLogSerializer(page, many=True).data)

    def post(self, request):
        serializer = MoodLogWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        log = services.create_mood_log(user=request.user, **serializer.validated_data)
        return Response(MoodLogSerializer(log).data, status=status.HTTP_201_CREATED)


class MoodLogDetailView(APIView):
    """GET, PATCH or DELETE one of the user's check-ins."""

    def get(self, request, pk):
        log = selectors.get_user_mood_log(request.user, pk)
        return Response(MoodLogSerializer(log).data)

    def patch(self, request, pk):
        log = selectors.get_user_mood_log(request.user, pk)
        serializer = MoodLogWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log = services.update_mood_log(log=log, **serializer.validated_data)
        return Response(MoodLogSerializer(log).data)

    def delete(self, request, pk):
        log = selectors.get_user_mood_log(request.user, pk)
        services.delete_mood_log(log=log)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MoodTrendView(APIView):
    """GET /mood/trends/?days=7&tz_offset=120: average mood per day, for the weekly chart."""

    def get(self, request):
        query = MoodTrendQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        trend = selectors.mood_trend(
            request.user,
            days=query.validated_data["days"],
            tz_offset=query.validated_data["tz_offset"],
        )
        return Response(trend)
