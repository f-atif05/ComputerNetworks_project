from tests.conftest import PASSWORD

API = "/api/v1"


def test_register_login_me(new_client):
    c = new_client()
    r = c.post(f"{API}/auth/register", json={"email": "A@Test.com", "password": PASSWORD})
    assert r.status_code == 201
    assert r.json()["data"]["role"] == "user"
    assert r.json()["data"]["email"] == "a@test.com"

    r = c.post(f"{API}/auth/login", json={"email": "a@test.com", "password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie

    r = c.get(f"{API}/auth/me")
    assert r.status_code == 200 and r.json()["data"]["role"] == "user"


def test_me_requires_login(new_client):
    assert new_client().get(f"{API}/auth/me").status_code == 401


def test_validation_errors_are_400_not_422(new_client):
    r = new_client().post(f"{API}/auth/register", json={"email": "not-an-email", "password": "short"})
    assert r.status_code == 400
    body = r.json()
    assert body["success"] is False and body["errors"]


def test_cannot_register_as_admin(new_client):
    r = new_client().post(
        f"{API}/auth/register", json={"email": "x@test.com", "password": PASSWORD, "role": "admin"}
    )
    assert r.status_code == 400  # unknown field rejected


def test_duplicate_email(new_client):
    c = new_client()
    payload = {"email": "d@test.com", "password": PASSWORD}
    assert c.post(f"{API}/auth/register", json=payload).status_code == 201
    assert c.post(f"{API}/auth/register", json=payload).status_code == 400


def test_same_message_for_unknown_email_and_wrong_password(new_client, make_user):
    make_user("real@test.com")
    c = new_client()
    a = c.post(f"{API}/auth/login", json={"email": "real@test.com", "password": "wrong-password"})
    b = c.post(f"{API}/auth/login", json={"email": "ghost@test.com", "password": "wrong-password"})
    assert a.status_code == b.status_code == 401
    assert a.json()["message"] == b.json()["message"]


def test_change_password(new_client, make_user, login):
    make_user("p@test.com")
    c = login("p@test.com")
    bad = c.post(f"{API}/auth/change-password", json={"old_password": "nope", "new_password": "NewPassw0rd!"})
    assert bad.status_code == 400
    ok = c.post(f"{API}/auth/change-password", json={"old_password": PASSWORD, "new_password": "NewPassw0rd!"})
    assert ok.status_code == 200
    assert c.get(f"{API}/auth/me").status_code == 200  # fresh cookie was issued

    other = new_client()
    assert other.post(f"{API}/auth/login", json={"email": "p@test.com", "password": PASSWORD}).status_code == 401
    assert other.post(f"{API}/auth/login", json={"email": "p@test.com", "password": "NewPassw0rd!"}).status_code == 200