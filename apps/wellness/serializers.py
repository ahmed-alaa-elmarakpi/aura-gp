from rest_framework import serializers
from .models import UserExerciseLog, WellnessDomain, WellnessExercise


class WellnessDomainSerializer(serializers.ModelSerializer):
    class Meta:
        model = WellnessDomain
        fields = ["id", "domain_name", "description"]
        read_only_fields = fields


class WellnessExerciseSerializer(serializers.ModelSerializer):
    """Compact form for lists. `instructions` are only in the detail form."""

    domain_name = serializers.CharField(source="domain.domain_name", read_only=True)
    category_label = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = WellnessExercise
        fields = [
            "id",
            "title",
            "category",
            "category_label",
            "duration_seconds",
            "domain",
            "domain_name",
        ]
        read_only_fields = fields


class WellnessExerciseDetailSerializer(WellnessExerciseSerializer):
    class Meta(WellnessExerciseSerializer.Meta):
        fields = [*WellnessExerciseSerializer.Meta.fields, "instructions"]
        read_only_fields = fields


class ExerciseFilterSerializer(serializers.Serializer):
    """Validates the query string of GET /exercises/ (?domain=1&category=breathing)."""

    domain = serializers.IntegerField(required=False, min_value=1)
    category = serializers.ChoiceField(
        choices=WellnessExercise.Category.choices, required=False
    )

class UserExerciseLogSerializer(serializers.ModelSerializer):
    """How a log is returned: the exercise comes nested, so history screens need no extra call."""

    exercise = WellnessExerciseSerializer(read_only=True)

    class Meta:
        model = UserExerciseLog
        fields = ["id", "exercise", "completed_at", "post_exercise_rating"]
        read_only_fields = fields


class ExerciseLogCreateSerializer(serializers.ModelSerializer):
    """Body of POST /exercise-logs/. The user comes from the token, never the body."""

    exercise = serializers.PrimaryKeyRelatedField(
        queryset=WellnessExercise.objects.select_related("domain")
    )

    class Meta:
        model = UserExerciseLog
        fields = ["exercise", "completed_at", "post_exercise_rating"]
        extra_kwargs = {
            "completed_at": {"required": False},
            "post_exercise_rating": {"required": False},  # 1-5, from the model validators
        }


class ExerciseLogRatingSerializer(serializers.Serializer):
    """Body of PATCH /exercise-logs/<id>/. Send null to clear the rating."""

    post_exercise_rating = serializers.IntegerField(
        min_value=1, max_value=5, allow_null=True
    )


class ExerciseLogFilterSerializer(serializers.Serializer):
    """Query string of GET /exercise-logs/ (?exercise=1&date_from=2026-12-01&date_to=2026-12-31)."""

    exercise = serializers.IntegerField(required=False, min_value=1)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs):
        date_from, date_to = attrs.get("date_from"), attrs.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError(
                {"date_from": ["date_from must not be after date_to."]}
            )
        return attrs
