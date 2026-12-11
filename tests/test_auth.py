"""Auth (`/api/v1/auth/*`) majburiy va qo‘shimcha avtomatik testlari."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from app.core.security import create_refresh_token
from app.models.user import User


def test_register_client_and_provider_returns_201(client: TestClient) -> None:
    """Mijoz va provider muvaffaqiyatli ro‘yxatdan o‘tadi, javobda parol bo‘lmaydi."""
    client_payload = {
        "email": "Aziz@Example.com",
        "password": "StrongPass123!",
        "full_name": "Aziz Karimov",
        "phone_number": "+998901234567",
        "role": "client",
    }
    resp_client = client.post("/api/v1/auth/register", json=client_payload)
    assert resp_client.status_code == 201
    body_client = resp_client.json()
    assert body_client["email"] == "aziz@example.com"
    assert body_client["role"] == "client"
    assert body_client["telegram_linked"] is False
    assert "password" not in body_client
    assert "hashed_password" not in body_client

    provider_payload = {
        "email": "barber@example.com",
        "password": "StrongPass123!",
        "full_name": "Barber Aziz",
        "phone_number": "+998901112233",
        "role": "provider",
    }
    resp_provider = client.post("/api/v1/auth/register", json=provider_payload)
    assert resp_provider.status_code == 201
    body_provider = resp_provider.json()
    assert body_provider["role"] == "provider"
    assert "password" not in body_provider
    assert "hashed_password" not in body_provider


def test_register_with_admin_role_returns_422(client: TestClient) -> None:
    """Ruxsat etilmagan `admin` roli bilan ro‘yxatdan o‘tish 422 bilan rad etiladi."""
    payload = {
        "email": "admin@example.com",
        "password": "StrongPass123!",
        "full_name": "Admin User",
        "phone_number": "+998901234567",
        "role": "admin",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422


def test_register_duplicate_email_returns_409(
    client: TestClient,
    client_user: User,
) -> None:
    """Mavjud email bilan qayta ro‘yxatdan o‘tish 409 Conflict qaytaradi."""
    payload = {
        "email": client_user.email.upper(),
        "password": "StrongPass123!",
        "full_name": "Boshqa Mijoz",
        "phone_number": "+998909876543",
        "role": "client",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


def test_login_wrong_password_returns_401(
    client: TestClient,
    client_user: User,
) -> None:
    """Noto‘g‘ri parol bilan login 401 Unauthorized qaytaradi."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": client_user.email, "password": "WrongPassword999"},
    )
    assert response.status_code == 401


def test_protected_endpoint_without_token_returns_401(client: TestClient) -> None:
    """Tokensiz himoyalangan `/api/v1/auth/me` endpointi 401 qaytaradi."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_login_and_get_me_returns_user_profile(
    client: TestClient,
    client_user: User,
) -> None:
    """To‘g‘ri login token juftini beradi va `/me` joriy profilni qaytaradi."""
    login_resp = client.post(
        "/api/v1/auth/login",
        data={"username": client_user.email, "password": "ClientPass123!"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    assert tokens["token_type"] == "bearer"
    assert tokens["access_token"]
    assert tokens["refresh_token"]

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_resp.status_code == 200
    me_body = me_resp.json()
    assert me_body["id"] == client_user.id
    assert me_body["email"] == client_user.email
    assert me_body["role"] == "client"


def test_refresh_token_returns_new_access_token(
    client: TestClient,
    client_user: User,
) -> None:
    """Yaroqli refresh token orqali yangi access token olinadi va u `/me` da ishlaydi."""
    refresh = create_refresh_token(client_user.id)
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == client_user.id


def test_refresh_token_cannot_access_protected_endpoint_returns_401(
    client: TestClient,
    client_user: User,
) -> None:
    """Refresh token access token sifatida ishlatilganda 401 bilan rad etiladi."""
    refresh = create_refresh_token(client_user.id)
    resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {refresh}"},
    )
    assert resp.status_code == 401


def test_patch_me_updates_name_and_phone_but_rejects_role_and_email(
    client: TestClient,
    client_user: User,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """`PATCH /auth/me` ism va telefonni yangilaydi, `role` va `email` ni esa rad etadi."""
    headers = auth_headers(client_user)

    resp_ok = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"full_name": "Azizbek Karimov", "phone_number": "+998901234568"},
    )
    assert resp_ok.status_code == 200
    body = resp_ok.json()
    assert body["full_name"] == "Azizbek Karimov"
    assert body["phone_number"] == "+998901234568"
    assert body["role"] == "client"

    resp_role = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"role": "provider"},
    )
    assert resp_role.status_code == 422

    resp_email = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"email": "new@example.com"},
    )
    assert resp_email.status_code == 422


def test_register_invalid_phone_or_weak_password_returns_422(client: TestClient) -> None:
    """Noto‘g‘ri telefon formati yoki zaif parol 422 bilan rad etiladi."""
    bad_phone = {
        "email": "u1@example.com",
        "password": "StrongPass123!",
        "full_name": "Test User",
        "phone_number": "901234567",
        "role": "client",
    }
    assert client.post("/api/v1/auth/register", json=bad_phone).status_code == 422

    weak_pass = {
        "email": "u2@example.com",
        "password": "onlyletters",
        "full_name": "Test User",
        "phone_number": "+998901234567",
        "role": "client",
    }
    assert client.post("/api/v1/auth/register", json=weak_pass).status_code == 422
