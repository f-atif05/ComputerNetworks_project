API = "/api/v1"
SECRET_KEYS = {"user_id", "email", "contact", "contact_encrypted", "password_hash"}


def _keys(obj):
    """All dict keys anywhere in a JSON structure."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _keys(item)


def test_department_only_sees_and_touches_its_own(make_user, login, complaint_payload):
    make_user("u@test.com")
    make_user("hostel@test.com", role="department", department="Hostel Office")
    make_user("transport@test.com", role="department", department="Transport Office")
    user, hostel, transport = login("u@test.com"), login("hostel@test.com"), login("transport@test.com")

    h_id = user.post(f"{API}/complaints", json=complaint_payload).json()["data"]["id"]
    t_id = user.post(f"{API}/complaints", json={**complaint_payload, "category": "transport"}).json()["data"]["id"]

    inbox = hostel.get(f"{API}/department/complaints").json()["data"]
    assert [c["id"] for c in inbox] == [h_id]

    # Hostel staff touching a Transport complaint -> 404 (not even confirmed to exist)
    assert hostel.post(f"{API}/complaints/{t_id}/replies", json={"message": "hi"}).status_code in (403, 404)
    assert hostel.patch(f"{API}/complaints/{t_id}/status", json={"status": "resolved"}).status_code in (403, 404)
    assert transport.post(f"{API}/complaints/{t_id}/replies", json={"message": "hi"}).status_code == 201


def test_staff_and_admin_responses_never_leak_identity(make_user, login, complaint_payload):
    make_user("u@test.com")
    make_user("admin@test.com", role="admin")
    make_user("hostel@test.com", role="department", department="Hostel Office")
    user, admin, hostel = login("u@test.com"), login("admin@test.com"), login("hostel@test.com")
    cid = user.post(f"{API}/complaints", json=complaint_payload).json()["data"]["id"]
    hostel.post(f"{API}/complaints/{cid}/replies", json={"message": "on it"})

    for response in (
        hostel.get(f"{API}/department/complaints"),
        admin.get(f"{API}/admin/complaints"),
    ):
        assert response.status_code == 200
        assert not (set(_keys(response.json())) & SECRET_KEYS)
        assert "u@test.com" not in response.text and "0300-1234567" not in response.text


def test_department_cannot_use_user_or_admin_routes(make_user, login):
    make_user("hostel@test.com", role="department", department="Hostel Office")
    hostel = login("hostel@test.com")
    assert hostel.get(f"{API}/complaints").status_code == 403
    assert hostel.post(f"{API}/admin/complaints/1/open-case").status_code == 403