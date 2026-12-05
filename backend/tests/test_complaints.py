API = "/api/v1"


def test_submit_is_routed_by_server(make_user, login, complaint_payload):
    make_user("u@test.com")
    c = login("u@test.com")
    r = c.post(f"{API}/complaints", json=complaint_payload)
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["department"] == "Hostel Office"
    assert data["status"] == "open"
    assert data["origin"] == "outside"
    assert data["tracking_code"].startswith("SB-")
    assert data["contact"] == "0300-1234567"  # owner sees own contact, decrypted
    assert "user_id" not in data


def test_origin_campus_for_local_client(make_user, login, complaint_payload):
    make_user("c@test.com")
    c = login("c@test.com", ip="127.0.0.1")
    assert c.post(f"{API}/complaints", json=complaint_payload).json()["data"]["origin"] == "campus"


def test_unknown_category_falls_in_validation(make_user, login, complaint_payload):
    make_user("u@test.com")
    c = login("u@test.com")
    r = c.post(f"{API}/complaints", json={**complaint_payload, "category": "weather"})
    assert r.status_code == 400


def test_client_cannot_choose_department(make_user, login, complaint_payload):
    make_user("u@test.com")
    c = login("u@test.com")
    r = c.post(f"{API}/complaints", json={**complaint_payload, "department_id": 1})
    assert r.status_code == 400


def test_list_get_delete_and_isolation_between_users(make_user, login, complaint_payload):
    make_user("a@test.com")
    make_user("b@test.com")
    a, b = login("a@test.com"), login("b@test.com")
    cid = a.post(f"{API}/complaints", json=complaint_payload).json()["data"]["id"]

    assert len(a.get(f"{API}/complaints").json()["data"]) == 1
    assert b.get(f"{API}/complaints").json()["data"] == []
    assert b.get(f"{API}/complaints/{cid}").status_code == 404
    assert b.delete(f"{API}/complaints/{cid}").status_code == 404

    assert a.get(f"{API}/complaints/{cid}").status_code == 200
    assert a.delete(f"{API}/complaints/{cid}").status_code == 200
    assert a.get(f"{API}/complaints/{cid}").status_code == 404


def test_user_sees_department_reply(make_user, login, complaint_payload):
    make_user("u@test.com")
    make_user("staff@test.com", role="department", department="Hostel Office")
    u, staff = login("u@test.com"), login("staff@test.com")
    cid = u.post(f"{API}/complaints", json=complaint_payload).json()["data"]["id"]

    assert staff.post(f"{API}/complaints/{cid}/replies", json={"message": "We are fixing it."}).status_code == 201
    mine = u.get(f"{API}/complaints/{cid}").json()["data"]
    assert mine["status"] == "in_progress"
    assert mine["replies"][0]["message"] == "We are fixing it."
    assert mine["replies"][0]["from"] == "Hostel Office"

    assert staff.patch(f"{API}/complaints/{cid}/status", json={"status": "resolved"}).status_code == 200
    assert u.get(f"{API}/complaints/{cid}").json()["data"]["status"] == "resolved"
    assert staff.patch(f"{API}/complaints/{cid}/status", json={"status": "nonsense"}).status_code == 400


def test_staff_cannot_submit_complaints(make_user, login, complaint_payload):
    make_user("staff@test.com", role="department", department="Hostel Office")
    assert login("staff@test.com").post(f"{API}/complaints", json=complaint_payload).status_code == 403