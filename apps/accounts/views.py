from django.db import transaction
from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .models import AssessmentResponse, DynamicProfile, TrustedContact
from .serializers import (
    AssessmentAnswerSerializer,
    AssessmentBulkSerializer,
    ChangePasswordSerializer,
    DynamicProfileSerializer,
    LoginSerializer,
    LogoutSerializer,
    SignUpSerializer,
    TrustedContactSerializer,
    UserSerializer,
    UserUpdateSerializer,
    issue_tokens,
)


class AuthThrottleMixin:
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class SignUpView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = SignUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"user": UserSerializer(user).data, "tokens": issue_tokens(user)},
            status=status.HTTP_201_CREATED,
        )


class LoginView(AuthThrottleMixin, APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            non_field = serializer.errors.get("non_field_errors", [])
            if any(getattr(e, "code", None) == "authentication" for e in non_field):
                return Response(
                    {"detail": "Invalid email or password."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.validated_data["user"]
        return Response({"user": UserSerializer(user).data, "tokens": issue_tokens(user)})


class RefreshView(AuthThrottleMixin, TokenRefreshView):
    pass


class LogoutView(APIView):
    """Blacklists the given refresh token so it can't be used again."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            if str(token["user_id"]) != str(request.user.pk):
                raise TokenError("Token does not belong to this user.")
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(AuthThrottleMixin, APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        # Sign the user out everywhere: blacklist every refresh token issued so far.
        for outstanding in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=outstanding)
        return Response({"tokens": issue_tokens(user)})


class ProfileView(generics.RetrieveUpdateAPIView):
    """The user's dynamic profile. Created on first access."""

    serializer_class = DynamicProfileSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        profile, _ = DynamicProfile.objects.get_or_create(user=self.request.user)
        return profile


class AssessmentView(APIView):
    """GET: the user's answers. POST: save answers (re-answering a question updates it)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = AssessmentResponse.objects.filter(user=request.user)
        return Response(AssessmentAnswerSerializer(qs, many=True).data)

    @transaction.atomic
    def post(self, request):
        serializer = AssessmentBulkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        saved = []
        for answer in serializer.validated_data["answers"]:
            obj, _ = AssessmentResponse.objects.update_or_create(
                user=request.user,
                question_code=answer["question_code"],
                defaults={"answer_score": answer["answer_score"]},
            )
            saved.append(obj)
        return Response(AssessmentAnswerSerializer(saved, many=True).data)


class TrustedContactViewSet(viewsets.ModelViewSet):
    serializer_class = TrustedContactSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Only the caller's own contacts: other users' ids return 404.
        return TrustedContact.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
