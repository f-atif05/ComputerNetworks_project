"""Test setup. Uses a SEPARATE PostgreSQL database (tests wipe all tables!).

PowerShell:
    $env:TEST_DATABASE_URL="postgresql+psycopg2://silentbox:PASSWORD@127.0.0.1:5432/silentbox_test"
    pytest
"""
import os
import sys

import pytest
from cryptography.fernet import Fernet

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TEST_DB = os.getenv("TEST_DATABASE_URL")
if not TEST_DB:
    raise RuntimeError("Set TEST_DATABASE_URL to a throwaway PostgreSQL database (tests wipe it).")

# Must be set BEFORE importing the app (config reads the environment at import time)
os.environ["DATABASE_URL"] = TEST_DB
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["FERNET_KEY"] = Fernet.generate_key().decode()
os.environ["COOKIE_SECURE"] = "false"
os.environ["SERVER_IP"] = "192.168.1.10"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Department, User  # noqa: E402
from app.routing import seed_departments  # noqa: E402
from app.security import hash_password  # noqa: E402

PASSWORD = "Passw0rd!x"


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def _clean_tables():
    with SessionLocal() as db:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
        seed_departments(db)
    yield


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def new_client():
    """Factory: each call gives an independent client (its own cookie jar)."""
    clients = []

    def make(ip: str = "203.0.113.5"):  # default = outside the campus
        c = TestClient(app, client=(ip, 50000))
        clients.append(c)
        return c

    yield make
    for c in clients:
        c.close()


@pytest.fixture
def make_user(db):
    def make(email, role="user", department=None):
        dept_id = None
        if department:
            dept_id = db.query(Department).filter(Department.name == department).one().id
        u = User(email=email, password_hash=hash_password(PASSWORD), role=role, department_id=dept_id)
        db.add(u)
        db.commit()
        return u

    return make


@pytest.fixture
def login(new_client):
    """login(email) -> a client that is already logged in."""

    def do(email, ip="203.0.113.5"):
        c = new_client(ip)
        r = c.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
        assert r.status_code == 200, r.text
        return c

    return do


@pytest.fixture
def complaint_payload():
    return {"category": "hostel", "text": "The hostel heater has been broken for a week.",
            "contact": "0300-1234567"}