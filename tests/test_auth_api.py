import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

SIGNUP = "/api/v1/auth/signup/"
LOGIN = "/api/v1/auth/login/"
REFRESH = "/api/v1/auth/token/refresh/"

User = get_user_model()
GOOD = {
    "full_name": "Sohila",
    "email": "Sohila@Example.com",
    "age": 22,
    "password": "S0me-Strong-Pass!",
}


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


def test_signup_creates_user_and_returns_tokens(client, db):
    r = client.post(SIGNUP, GOOD, format="json")
    assert r.status_code == 201
    assert set(r.data["tokens"]) == {"access", "refresh"}
    assert r.data["user"]["email"] == "sohila@example.com"
    assert "password" not in r.data["user"]
    user = User.objects.get(email="sohila@example.com")
    assert user.check_password(GOOD["password"])
    assert user.role == "user"


def test_signup_cannot_set_role_or_staff(client, db):
    client.post(SIGNUP, {**GOOD, "role": "admin", "is_staff": True}, format="json")
    user = User.objects.get(email="sohila@example.com")
    assert user.role == "user" and not user.is_staff


def test_signup_duplicate_email_case_insensitive(client, db):
    client.post(SIGNUP, GOOD, format="json")
    r = client.post(SIGNUP, {**GOOD, "email": "SOHILA@example.com"}, format="json")
    assert r.status_code == 400
    assert "email" in r.json()["error"]["details"]


@pytest.mark.parametrize("age", [15, 121])
def test_signup_age_bounds(client, db, age):
    r = client.post(SIGNUP, {**GOOD, "age": age}, format="json")
    assert r.status_code == 400
    assert "age" in r.json()["error"]["details"]


def test_signup_weak_password_rejected(client, db):
    r = client.post(SIGNUP, {**GOOD, "password": "12345678"}, format="json")
    assert r.status_code == 400
    assert "password" in r.json()["error"]["details"]


def test_login_success(client, db):
    client.post(SIGNUP, GOOD, format="json")
    r = client.post(
        LOGIN, {"email": "SOHILA@example.com", "password": GOOD["password"]}, format="json"
    )
    assert r.status_code == 200
    assert set(r.data["tokens"]) == {"access", "refresh"}


def test_login_wrong_password_and_unknown_email_same_response(client, db):
    client.post(SIGNUP, GOOD, format="json")
    bad_pw = client.post(LOGIN, {"email": GOOD["email"], "password": "nope"}, format="json")
    unknown = client.post(LOGIN, {"email": "x@example.com", "password": "nope"}, format="json")
    assert bad_pw.status_code == unknown.status_code == 401
    assert bad_pw.data == unknown.data


def test_login_inactive_user_rejected(client, db):
    client.post(SIGNUP, GOOD, format="json")
    User.objects.update(is_active=False)
    r = client.post(
        LOGIN, {"email": GOOD["email"], "password": GOOD["password"]}, format="json"
    )
    assert r.status_code == 401


def test_login_missing_fields_is_400(client, db):
    assert client.post(LOGIN, {}, format="json").status_code == 400


def test_refresh_returns_new_access(client, db):
    tokens = client.post(SIGNUP, GOOD, format="json").data["tokens"]
    r = client.post(REFRESH, {"refresh": tokens["refresh"]}, format="json")
    assert r.status_code == 200
    assert "access" in r.data


def test_login_is_throttled(client, db):
    for _ in range(10):
        client.post(LOGIN, {"email": "x@example.com", "password": "nope"}, format="json")
    r = client.post(LOGIN, {"email": "x@example.com", "password": "nope"}, format="json")
    assert r.status_code == 429
