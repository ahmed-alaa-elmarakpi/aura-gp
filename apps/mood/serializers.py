from rest_framework import serializers
from .models import MoodLog


class MoodLogSerializer(serializers.ModelSerializer):
    """How a check-in is returned. `notes` are decrypted: it is the user's own data."""

    class Meta:
        model = MoodLog
        fields = ["id", "mood_score", "emotion_tag", "notes", "logged_at"]
        read_only_fields = fields


class MoodLogWriteSerializer(serializers.Serializer):
    """Body of POST /logs/ (mood_score required) and PATCH /logs/<id>/ (everything optional)."""

    mood_score = serializers.IntegerField(min_value=1, max_value=5)
    emotion_tag = serializers.CharField(max_length=50, required=False, allow_blank=True)
    notes = serializers.CharField(
        max_length=5000, required=False, allow_blank=True, trim_whitespace=False
    )
    logged_at = serializers.DateTimeField(required=False)


class _TzOffsetMixin(serializers.Serializer):
    tz_offset = serializers.IntegerField(
        required=False, default=0, min_value=-840, max_value=840
    )


class MoodLogFilterSerializer(_TzOffsetMixin):
    """Query string of GET /logs/ (?date_from=2026-12-01&date_to=2026-12-31&tz_offset=120)."""

    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs):
        date_from, date_to = attrs.get("date_from"), attrs.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError(
                {"date_from": ["date_from must not be after date_to."]}
            )
        return attrs


class MoodTrendQuerySerializer(_TzOffsetMixin):
    """Query string of GET /trends/ (?days=7&tz_offset=120)."""

    days = serializers.IntegerField(required=False, default=7, min_value=1, max_value=90)
