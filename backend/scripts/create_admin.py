"""Create an admin (or department staff) account from the command line.

    python scripts/create_admin.py admin@silentbox.com
    python scripts/create_admin.py hostel@silentbox.com --role department --department "Hostel Office"
"""
import argparse
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Department, User  # noqa: E402
from app.routing import seed_departments  # noqa: E402
from app.security import hash_password  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("email")
    p.add_argument("--role", choices=["admin", "department"], default="admin")
    p.add_argument("--department", help="department name (required for --role department)")
    p.add_argument("--password", help="omit to be prompted (safer: not saved in shell history)")
    args = p.parse_args()

    password = args.password or getpass.getpass("Password (min 8 chars): ")
    if len(password) < 8 or len(password.encode()) > 72:
        sys.exit("Password must be 8-72 bytes long.")

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_departments(db)
        dept_id = None
        if args.role == "department":
            dept = db.query(Department).filter(Department.name == args.department).first()
            if dept is None:
                sys.exit(f"Department {args.department!r} not found.")
            dept_id = dept.id
        email = args.email.lower()
        if db.query(User).filter(User.email == email).first():
            sys.exit("That email already exists.")
        db.add(User(email=email, password_hash=hash_password(password), role=args.role, department_id=dept_id))
        db.commit()
    print(f"Created {args.role}: {email}")


if __name__ == "__main__":
    main()