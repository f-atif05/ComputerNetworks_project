from app.models import RevokedToken

API = "/api/v1"


def test_old_token_rejected_after_logout(make_user, login, new_client, db):
    make_user("u@test.com")
    c = login("u@test.com")
    stolen = c.cookies.get("token")  # an attacker who copied the JWT
    assert c.get(f"{API}/auth/me").status_code == 200

    assert c.post(f"{API}/auth/logout").status_code == 200
    assert c.get(f"{API}/auth/me").status_code == 401  # cookie cleared
    assert db.query(RevokedToken).count() == 1

    attacker = new_client()
    attacker.cookies.set("token", stolen)
    r = attacker.get(f"{API}/auth/me")
    assert r.status_code == 401  # still signed + unexpired, but revoked
    assert "revoked" in r.json()["message"].lower()


def test_garbage_and_tampered_tokens_rejected(new_client, make_user, login):
    make_user("u@test.com")
    good = login("u@test.com").cookies.get("token")
    for bad in ("garbage", good[:-3] + "abc"):
        c = new_client()
        c.cookies.set("token", bad)
        assert c.get(f"{API}/auth/me").status_code == 401