import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.models import AssessmentResponse, TrustedContact

User = get_user_model()
PASSWORD = "S0me-Strong-Pass!"


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()


def make_user(email="a@example.com", **kw):
    return User.objects.create_user(
        email=email, password=PASSWORD, full_name="A", age=22, **kw
    )


@pytest.fixture
def user(db):
    return make_user()


@pytest.fixture
def other(db):
    return make_user("b@example.com")


@pytest.fixture
def api(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


# ---- auth required -------------------------------------------------------

@pytest.mark.parametrize(
    "method,url",
    [
        ("get", "/api/v1/me/"),
        ("get", "/api/v1/profile/"),
        ("get", "/api/v1/assessments/"),
        ("get", "/api/v1/trusted-contacts/"),
        ("post", "/api/v1/auth/logout/"),
        ("post", "/api/v1/auth/change-password/"),
    ],
)
def test_requires_authentication(db, method, url):
    assert getattr(APIClient(), method)(url).status_code == 401


# ---- me ------------------------------------------------------------------

def test_me_get(api, user):
    r = api.get("/api/v1/me/")
    assert r.status_code == 200
    assert r.data["email"] == user.email


def test_me_patch_only_name_and_age(api, user):
    r = api.patch(
        "/api/v1/me/",
        {"full_name": "New", "age": 30, "role": "admin", "email": "z@z.com", "is_staff": True},
        format="json",
    )
    assert r.status_code == 200
    user.refresh_from_db()
    assert (user.full_name, user.age) == ("New", 30)
    assert user.role == "user" and user.email == "a@example.com" and not user.is_staff


def test_me_patch_age_validation(api):
    assert api.patch("/api/v1/me/", {"age": 10}, format="json").status_code == 400


# ---- logout / change password -------------------------------------------

def login(email="a@example.com", password=PASSWORD):
    c = APIClient()
    r = c.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert r.status_code == 200
    return c, r.data["tokens"]


def test_logout_blacklists_refresh_token(user):
    c, tokens = login()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    assert c.post("/api/v1/auth/logout/", {"refresh": tokens["refresh"]}, format="json").status_code == 204
    r = c.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert r.status_code == 401


def test_logout_rejects_garbage_token(api):
    r = api.post("/api/v1/auth/logout/", {"refresh": "nope"}, format="json")
    assert r.status_code == 400


def test_logout_rejects_other_users_token(user, other):
    _, other_tokens = login("b@example.com")
    c = APIClient()
    c.force_authenticate(user)
    r = c.post("/api/v1/auth/logout/", {"refresh": other_tokens["refresh"]}, format="json")
    assert r.status_code == 400


def test_change_password(user):
    c, tokens = login()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    r = c.post(
        "/api/auth/change-password/",
        {"old_password": PASSWORD, "new_password": "An0ther-Strong-Pass!"},
        format="json",
    )
    assert r.status_code == 200 and "access" in r.data["tokens"]
    user.refresh_from_db()
    assert user.check_password("An0ther-Strong-Pass!")
    # old refresh token no longer works
    r = APIClient().post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert r.status_code == 401


def test_change_password_wrong_old_or_weak_new(api):
    assert api.post(
        "/api/v1/auth/change-password/",
        {"old_password": "wrong", "new_password": "An0ther-Strong-Pass!"},
        format="json",
    ).status_code == 400
    r = api.post(
        "/api/v1/auth/change-password/",
        {"old_password": PASSWORD, "new_password": "12345678"},
        format="json",
    )
    assert r.status_code == 400 and "new_password" in r.json()["error"]["details"]


# ---- profile -------------------------------------------------------------

def test_profile_created_on_first_get(api, user):
    r = api.get("/api/v1/profile/")
    assert r.status_code == 200
    assert r.data["onboarding_skipped"] is False
    assert r.data["dominant_domains"] == []
    assert user.dynamic_profile


def test_profile_patch_only_onboarding_flag(api, user):
    r = api.patch(
        "/api/v1/profile/",
        {"onboarding_skipped": True, "dominant_domains": ["x"]},
        format="json",
    )
    assert r.status_code == 200
    user.dynamic_profile.refresh_from_db()
    assert user.dynamic_profile.onboarding_skipped is True
    assert user.dynamic_profile.dominant_domains == []


# ---- assessments ---------------------------------------------------------

def test_assessments_bulk_upsert_and_list(api, user):
    body = {"answers": [{"question_code": "Q1", "answer_score": 3}, {"question_code": "Q2", "answer_score": 1}]}
    assert api.post("/api/v1/assessments/", body, format="json").status_code == 200
    body = {"answers": [{"question_code": "Q1", "answer_score": 5}]}
    assert api.post("/api/v1/assessments/", body, format="json").status_code == 200
    assert AssessmentResponse.objects.filter(user=user).count() == 2
    got = {a["question_code"]: a["answer_score"] for a in api.get("/api/v1/assessments/").data}
    assert got == {"Q1": 5, "Q2": 1}


def test_assessments_validation(api):
    assert api.post("/api/v1/assessments/", {"answers": []}, format="json").status_code == 400
    dup = {"answers": [{"question_code": "Q1", "answer_score": 1}, {"question_code": "Q1", "answer_score": 2}]}
    assert api.post("/api/v1/assessments/", dup, format="json").status_code == 400


def test_assessments_are_private(api, other):
    AssessmentResponse.objects.create(user=other, question_code="Q9", answer_score=2)
    assert api.get("/api/v1/assessments/").data == []


# ---- trusted contacts ----------------------------------------------------

CONTACT = {"contact_name": "Mona", "phone_number": "+20 100 000 0000", "relationship": "sister"}


def test_contact_crud(api, user):
    r = api.post("/api/v1/trusted-contacts/", CONTACT, format="json")
    assert r.status_code == 201
    cid = r.data["id"]
    assert api.get("/api/v1/trusted-contacts/").data[0]["id"] == cid
    assert api.patch(f"/api/v1/trusted-contacts/{cid}/", {"relationship": "friend"}, format="json").status_code == 200
    assert api.delete(f"/api/v1/trusted-contacts/{cid}/").status_code == 204
    assert TrustedContact.objects.filter(user=user).count() == 0


def test_only_one_primary_contact_swaps(api, user):
    a = api.post("/api/v1/trusted-contacts/", {**CONTACT, "is_primary": True}, format="json").data["id"]
    b = api.post("/api/v1/trusted-contacts/", {**CONTACT, "contact_name": "Ali", "is_primary": True}, format="json").data["id"]
    assert TrustedContact.objects.get(pk=a).is_primary is False
    assert TrustedContact.objects.get(pk=b).is_primary is True
    # promoting via PATCH swaps too
    assert api.patch(f"/api/v1/trusted-contacts/{a}/", {"is_primary": True}, format="json").status_code == 200
    assert TrustedContact.objects.filter(user=user, is_primary=True).count() == 1
    assert TrustedContact.objects.get(pk=a).is_primary is True


def test_contact_phone_validation(api):
    r = api.post("/api/v1/trusted-contacts/", {**CONTACT, "phone_number": "abc"}, format="json")
    assert r.status_code == 400


def test_cannot_touch_other_users_contacts(api, other):
    c = TrustedContact.objects.create(user=other, **CONTACT)
    assert api.get(f"/api/v1/trusted-contacts/{c.pk}/").status_code == 404
    assert api.patch(f"/api/v1/trusted-contacts/{c.pk}/", {"contact_name": "x"}, format="json").status_code == 404
    assert api.delete(f"/api/v1/trusted-contacts/{c.pk}/").status_code == 404
    assert api.get("/api/v1/trusted-contacts/").data == []
