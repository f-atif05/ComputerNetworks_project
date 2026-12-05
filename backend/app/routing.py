"""Category -> department routing. The server decides; the client never chooses."""
from sqlalchemy.orm import Session

from app.models import Department

FALLBACK_DEPARTMENT = "General"

CATEGORY_TO_DEPARTMENT = {
    "hostel": "Hostel Office",
    "transport": "Transport Office",
    "academics": "Academic Office",
    "cafeteria": "Cafeteria Management",
    "library": "Library",
    "it_services": "IT Services",
    "other": FALLBACK_DEPARTMENT,
}
ALLOWED_CATEGORIES = tuple(CATEGORY_TO_DEPARTMENT)


def seed_departments(db: Session) -> None:
    wanted = set(CATEGORY_TO_DEPARTMENT.values()) | {FALLBACK_DEPARTMENT}
    existing = {name for (name,) in db.query(Department.name).all()}
    for name in sorted(wanted - existing):
        db.add(Department(name=name))
    db.commit()


def route_department(db: Session, category: str) -> Department:
    name = CATEGORY_TO_DEPARTMENT.get(category, FALLBACK_DEPARTMENT)
    dept = db.query(Department).filter(Department.name == name).first()
    if dept is None:  # mapped department was deleted/renamed -> fall back
        dept = db.query(Department).filter(Department.name == FALLBACK_DEPARTMENT).first()
    if dept is None:
        dept = Department(name=FALLBACK_DEPARTMENT)
        db.add(dept)
        db.flush()
    return dept