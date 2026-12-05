from tests.conftest import PASSWORD

API = "/api/v1"


def test_lockout_after_five_failures(make_user, new_client):
    make_user("u@test.com")
    c = new_client()
    for _ in range(5):
        assert c.post(f"{API}/auth/login", json={"email": "u@test.com", "password": "wrong-pass"}).status_code == 401

    r = c.post(f"{API}/auth/login", json={"email": "u@test.com", "password": "wrong-pass"})
    assert r.status_code == 429 and "Retry-After" in r.headers
    assert "too many" in r.json()["message"].lower()

    # even the CORRECT password is refused during the lockout
    assert c.post(f"{API}/auth/login", json={"email": "u@test.com", "password": PASSWORD}).status_code == 429

    # a different IP is not locked out (limit is per email + IP)
    other = new_client("198.51.100.7")
    assert other.post(f"{API}/auth/login", json={"email": "u@test.com", "password": PASSWORD}).status_code == 200


def test_unknown_email_is_throttled_too(new_client):
    c = new_client()
    for _ in range(5):
        assert c.post(f"{API}/auth/login", json={"email": "ghost@test.com", "password": "whatever1"}).status_code == 401
    assert c.post(f"{API}/auth/login", json={"email": "ghost@test.com", "password": "whatever1"}).status_code == 429


def test_success_resets_failures(make_user, new_client):
    make_user("u@test.com")
    c = new_client()
    for _ in range(4):
        c.post(f"{API}/auth/login", json={"email": "u@test.com", "password": "wrong-pass"})
    assert c.post(f"{API}/auth/login", json={"email": "u@test.com", "password": PASSWORD}).status_code == 200
    for _ in range(4):
        assert c.post(f"{API}/auth/login", json={"email": "u@test.com", "password": "wrong-pass"}).status_code == 401