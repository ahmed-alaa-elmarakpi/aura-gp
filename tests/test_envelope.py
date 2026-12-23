"""The response contract: one success shape, one error shape."""

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import RequestFactory
from rest_framework.test import APIClient

from common.views import api_not_found, api_server_error

User = get_user_model()
PASSWORD = "S0me-Strong-Pass!"


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()


@pytest.fixture
def user(db):
    return User.objects.create_user(email="a@example.com", password=PASSWORD, full_name="A", age=22)


@pytest.fixture
def api(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def assert_error(r, status, code):
    body = r.json()
    assert r.status_code == status
    assert body["success"] is False
    assert set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"]
    assert "data" not in body
    return body["error"]


# ---- success -------------------------------------------------------------

def test_success_object_is_wrapped(api, user):
    body = api.get("/api/me/").json()
    assert body["success"] is True
    assert body["data"]["email"] == user.email
    assert "error" not in body


def test_success_list_is_wrapped(api):
    body = api.get("/api/trusted-contacts/").json()
    assert body == {"success": True, "data": []}


def test_created_is_wrapped(db):
    r = APIClient().post(
        "/api/auth/signup/",
        {"full_name": "A", "email": "n@example.com", "age": 20, "password": PASSWORD},
        format="json",
    )
    body = r.json()
    assert r.status_code == 201 and body["success"] is True
    assert set(body["data"]) == {"user", "tokens"}


def test_204_has_empty_body(api):
    contact = api.post(
        "/api/trusted-contacts/",
        {"contact_name": "M", "phone_number": "12345", "relationship": "x"},
        format="json",
    ).json()["data"]
    r = api.delete(f"/api/trusted-contacts/{contact['id']}/")
    assert r.status_code == 204 and r.content == b""


# ---- errors --------------------------------------------------------------

def test_validation_error_shape(db):
    err = assert_error(APIClient().post("/api/auth/signup/", {}, format="json"), 400, "validation_error")
    assert err["details"]["email"] == ["This field is required."]


def test_non_field_validation_error(api):
    err = assert_error(api.post("/api/assessments/", {"answers": []}, format="json"), 400, "validation_error")
    assert "answers" in err["details"]


def test_not_authenticated(db):
    err = assert_error(APIClient().get("/api/me/"), 401, "not_authenticated")
    assert err["details"] is None


def test_invalid_access_token(db):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer garbage")
    assert_error(c.get("/api/me/"), 401, "token_not_valid")


def test_invalid_refresh_token(db):
    r = APIClient().post("/api/auth/token/refresh/", {"refresh": "garbage"}, format="json")
    assert_error(r, 401, "token_not_valid")


def test_bad_credentials_same_for_unknown_and_wrong_password(user):
    c = APIClient()
    wrong = c.post("/api/auth/login/", {"email": user.email, "password": "nope"}, format="json")
    unknown = c.post("/api/auth/login/", {"email": "x@example.com", "password": "nope"}, format="json")
    assert_error(wrong, 401, "invalid_credentials")
    assert wrong.json() == unknown.json()


def test_logout_bad_token_is_field_error(api):
    err = assert_error(api.post("/api/auth/logout/", {"refresh": "garbage"}, format="json"), 400, "validation_error")
    assert "refresh" in err["details"]


def test_not_found(api):
    assert_error(api.get("/api/trusted-contacts/999999/"), 404, "not_found")


def test_method_not_allowed(api):
    assert_error(api.delete("/api/me/"), 405, "method_not_allowed")


def test_malformed_json(api):
    r = api.post("/api/assessments/", "{not json", content_type="application/json")
    assert_error(r, 400, "parse_error")


def test_throttled_has_retry_after(db):
    c = APIClient()
    for _ in range(10):
        c.post("/api/auth/login/", {"email": "x@example.com", "password": "x"}, format="json")
    r = c.post("/api/auth/login/", {"email": "x@example.com", "password": "x"}, format="json")
    err = assert_error(r, 429, "throttled")
    assert isinstance(err["details"]["retry_after"], int)
    assert int(r["Retry-After"]) == err["details"]["retry_after"]


def test_unknown_api_path_is_json_404(db):
    err = assert_error(APIClient().get("/api/does-not-exist/"), 404, "not_found")
    assert err["details"] is None


def test_404_and_500_handlers_only_json_for_api_paths():
    rf = RequestFactory()
    assert api_not_found(rf.get("/api/x/")).status_code == 404
    assert api_not_found(rf.get("/api/x/"))["Content-Type"] == "application/json"
    assert api_not_found(rf.get("/other/"))["Content-Type"].startswith("text/html")
    r = api_server_error(rf.get("/api/x/"))
    assert r.status_code == 500 and b"server_error" in r.content
    assert api_server_error(rf.get("/other/"))["Content-Type"].startswith("text/html")
