from app.models import AuditLog

API = "/api/v1"


def test_open_case_reveals_contact_and_writes_audit(make_user, login, db, complaint_payload):
    admin_user = make_user("admin@test.com", role="admin")
    make_user("u@test.com")
    admin, user = login("admin@test.com"), login("u@test.com")
    cid = user.post(f"{API}/complaints", json=complaint_payload).json()["data"]["id"]

    # lists never contain the contact
    assert "0300-1234567" not in admin.get(f"{API}/admin/complaints").text

    r = admin.post(f"{API}/admin/complaints/{cid}/open-case")
    assert r.status_code == 200
    assert r.json()["data"]["contact"] == "0300-1234567"

    rows = db.query(AuditLog).all()
    assert len(rows) == 1
    assert rows[0].actor_id == admin_user.id and rows[0].complaint_id == cid and rows[0].action == "open_case"

    admin.post(f"{API}/admin/complaints/{cid}/open-case")
    assert db.query(AuditLog).count() == 2  # every open is logged


def test_open_case_missing_complaint_and_permissions(make_user, login, new_client):
    make_user("admin@test.com", role="admin")
    make_user("u@test.com")
    assert login("admin@test.com").post(f"{API}/admin/complaints/9999/open-case").status_code == 404
    assert login("u@test.com").post(f"{API}/admin/complaints/1/open-case").status_code == 403
    assert new_client().post(f"{API}/admin/complaints/1/open-case").status_code == 401


def test_audit_survives_withdrawn_complaint(make_user, login, db, complaint_payload):
    make_user("admin@test.com", role="admin")
    make_user("u@test.com")
    admin, user = login("admin@test.com"), login("u@test.com")
    cid = user.post(f"{API}/complaints", json=complaint_payload).json()["data"]["id"]
    admin.post(f"{API}/admin/complaints/{cid}/open-case")
    user.delete(f"{API}/complaints/{cid}")
    assert db.query(AuditLog).count() == 1