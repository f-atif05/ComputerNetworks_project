API = "/api/v1"


def test_admin_route_401_when_logged_out(new_client):
    assert new_client().get(f"{API}/admin/stats").status_code == 401


def test_admin_route_403_for_normal_user(make_user, login):
    make_user("u@test.com")
    assert login("u@test.com").get(f"{API}/admin/stats").status_code == 403


def test_admin_route_403_for_department_staff(make_user, login):
    make_user("s@test.com", role="department", department="Library")
    assert login("s@test.com").get(f"{API}/admin/complaints").status_code == 403


def test_admin_can_create_department_staff_and_reassign(make_user, login, complaint_payload):
    make_user("admin@test.com", role="admin")
    make_user("u@test.com")
    admin, user = login("admin@test.com"), login("u@test.com")

    r = admin.post(f"{API}/admin/departments", json={"name": "Security"})
    assert r.status_code == 201
    dept_id = r.json()["data"]["id"]
    assert admin.post(f"{API}/admin/departments", json={"name": "Security"}).status_code == 400

    r = admin.post(f"{API}/admin/staff", json={"email": "sec@test.com", "password": "Passw0rd!x", "department_id": dept_id})
    assert r.status_code == 201

    cid = user.post(f"{API}/complaints", json=complaint_payload).json()["data"]["id"]
    r = admin.patch(f"{API}/complaints/{cid}/department", json={"department_id": dept_id})
    assert r.status_code == 200 and r.json()["data"]["department"] == "Security"
    assert admin.patch(f"{API}/complaints/{cid}/department", json={"department_id": 9999}).status_code == 404
    assert user.patch(f"{API}/complaints/{cid}/department", json={"department_id": dept_id}).status_code == 403


def test_admin_stats(make_user, login, complaint_payload):
    make_user("admin@test.com", role="admin")
    make_user("u@test.com")
    admin, user = login("admin@test.com"), login("u@test.com")
    user.post(f"{API}/complaints", json=complaint_payload)
    user.post(f"{API}/complaints", json={**complaint_payload, "category": "transport"})
    data = admin.get(f"{API}/admin/stats").json()["data"]
    assert data["total"] == 2
    assert data["by_category"] == {"hostel": 1, "transport": 1}
    assert data["by_status"] == {"open": 2}
    assert data["by_origin"] == {"outside": 2}
    assert data["by_department"]["Hostel Office"] == 1