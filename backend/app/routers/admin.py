"""Admin-only: list (identity hidden), departments, staff, open-case (audited), stats."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crypto import decrypt
from app.deps import get_db, require_roles
from app.models import AuditLog, Complaint, Department, User
from app.schemas import DepartmentCreate, StaffCreate, complaint_staff_view, ok
from app.security import hash_password

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/complaints")
def all_complaints(admin=Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = db.query(Complaint).order_by(Complaint.id.desc()).all()
    return ok([complaint_staff_view(c) for c in rows])  # no user_id, email or contact


@router.get("/departments")
def list_departments(admin=Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = db.query(Department).order_by(Department.id).all()
    return ok([{"id": d.id, "name": d.name} for d in rows])


@router.post("/departments", status_code=201)
def create_department(
    body: DepartmentCreate, admin=Depends(require_roles("admin")), db: Session = Depends(get_db)
):
    if db.query(Department).filter(Department.name == body.name).first():
        raise HTTPException(status_code=400, detail="Department already exists")
    dept = Department(name=body.name)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return ok({"id": dept.id, "name": dept.name}, "Department created")


@router.post("/staff", status_code=201)
def create_staff(
    body: StaffCreate, admin=Depends(require_roles("admin")), db: Session = Depends(get_db)
):
    if db.get(Department, body.department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        role="department",
        department_id=body.department_id,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email is already registered")
    return ok({"id": user.id, "email": user.email, "role": user.role}, "Staff account created")


@router.post("/complaints/{complaint_id}/open-case")
def open_case(
    complaint_id: int, admin=Depends(require_roles("admin")), db: Session = Depends(get_db)
):
    """The ONLY place the contact field is decrypted for staff. Always audited."""
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")

    db.add(AuditLog(actor_id=admin.id, action="open_case", complaint_id=complaint.id))
    db.commit()  # the audit row is saved BEFORE the secret leaves the server

    contact = decrypt(complaint.contact_encrypted) if complaint.contact_encrypted else None
    return ok({"complaint_id": complaint.id, "contact": contact}, "Case opened (audited)")


@router.get("/stats")
def stats(admin=Depends(require_roles("admin")), db: Session = Depends(get_db)):
    def grouped(column):  # SQLAlchemy GROUP BY, no string SQL
        return {k: n for k, n in db.query(column, func.count(Complaint.id)).group_by(column).all()}

    by_department = {
        name: n
        for name, n in db.query(Department.name, func.count(Complaint.id))
        .join(Complaint, Complaint.department_id == Department.id)
        .group_by(Department.name)
        .all()
    }
    return ok(
        {
            "total": db.query(func.count(Complaint.id)).scalar(),
            "by_category": grouped(Complaint.category),
            "by_status": grouped(Complaint.status),
            "by_origin": grouped(Complaint.origin),
            "by_department": by_department,
        }
    )