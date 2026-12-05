from app.crypto import decrypt
from app.models import Complaint, User

API = "/api/v1"


def test_contact_encrypted_in_db_and_decrypted_by_api(make_user, login, db, complaint_payload):
    make_user("u@test.com")
    c = login("u@test.com")
    api = c.post(f"{API}/complaints", json=complaint_payload).json()["data"]

    row = db.query(Complaint).filter(Complaint.id == api["id"]).one()
    assert row.contact_encrypted != complaint_payload["contact"]
    assert "0300" not in row.contact_encrypted
    assert row.contact_encrypted.startswith("gAAAA")  # Fernet token
    assert decrypt(row.contact_encrypted) == complaint_payload["contact"]
    assert api["contact"] == complaint_payload["contact"]  # API returns it decrypted


def test_password_is_bcrypt_hashed(make_user, db):
    make_user("u@test.com")
    stored = db.query(User).filter(User.email == "u@test.com").one().password_hash
    assert stored.startswith("$2") and "Passw0rd" not in stored