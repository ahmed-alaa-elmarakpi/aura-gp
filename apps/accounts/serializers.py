from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import RegexValidator
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from common.exceptions import InvalidCredentials
from .models import AssessmentResponse, DynamicProfile, TrustedContact

User = get_user_model()


def issue_tokens(user) -> dict:
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "full_name", "email", "age", "role", "created_at"]
        read_only_fields = fields


class SignUpSerializer(serializers.ModelSerializer):
    # Passwords are never returned. `role` is deliberately not accepted here,
    # so nobody can sign up as an admin.
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["full_name", "email", "age", "password"]
        extra_kwargs = {"email": {"validators": []}}  # uniqueness checked below

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, attrs):
        # Run the configured password validators with the user's own details.
        candidate = User(
            email=attrs.get("email"),
            full_name=attrs.get("full_name", ""),
        )
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get("request"),
            email=attrs["email"].lower(),
            password=attrs["password"],
        )
        # Same message for unknown email, wrong password and inactive account,
        # so the response doesn't reveal which accounts exist.
        if user is None:
            raise InvalidCredentials()
        attrs["user"] = user
        return attrs


class UserUpdateSerializer(serializers.ModelSerializer):
    """Fields a user may change about themselves. Email and role are not editable."""

    class Meta:
        model = User
        fields = ["full_name", "age"]


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, style={"input_type": "password"})
    new_password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect.")
        return value

    def validate(self, attrs):
        try:
            validate_password(attrs["new_password"], user=self.context["request"].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)}) from exc
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class DynamicProfileSerializer(serializers.ModelSerializer):
    """The analysis fields are derived by the system, so clients can only read them."""

    class Meta:
        model = DynamicProfile
        fields = [
            "onboarding_skipped",
            "dominant_domains",
            "emotional_patterns",
            "recurring_triggers",
            "cognitive_distortions",
            "updated_at",
        ]
        read_only_fields = [
            "dominant_domains",
            "emotional_patterns",
            "recurring_triggers",
            "cognitive_distortions",
            "updated_at",
        ]


class AssessmentAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssessmentResponse
        fields = ["question_code", "answer_score", "submitted_at"]
        read_only_fields = ["submitted_at"]
        extra_kwargs = {"question_code": {"validators": []}}  # upsert, not insert-only


class AssessmentBulkSerializer(serializers.Serializer):
    answers = AssessmentAnswerSerializer(many=True, allow_empty=False)

    def validate_answers(self, answers):
        codes = [a["question_code"] for a in answers]
        if len(codes) != len(set(codes)):
            raise serializers.ValidationError("Duplicate question_code in request.")
        return answers


phone_validator = RegexValidator(
    r"^(?!.* {2})(?=.{5,30}\Z)\+?(?:[ ()]*[0-9]){5,}[ ()]*\Z",
    "Enter a valid phone number (at least 5 digits, no consecutive spaces, () and optional leading +).",
)


class TrustedContactSerializer(serializers.ModelSerializer):
    phone_number = serializers.CharField(max_length=30, validators=[phone_validator])

    class Meta:
        model = TrustedContact
        fields = ["id", "contact_name", "phone_number", "relationship", "is_primary"]
        read_only_fields = ["id"]

    @transaction.atomic
    def _demote_other_primaries(self, user, keep_pk=None):
        qs = TrustedContact.objects.filter(user=user, is_primary=True)
        if keep_pk is not None:
            qs = qs.exclude(pk=keep_pk)
        qs.update(is_primary=False)

    @transaction.atomic
    def create(self, validated_data):
        user = validated_data["user"]
        if validated_data.get("is_primary"):
            self._demote_other_primaries(user)
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        if validated_data.get("is_primary"):
            self._demote_other_primaries(instance.user, keep_pk=instance.pk)
        return super().update(instance, validated_data)
