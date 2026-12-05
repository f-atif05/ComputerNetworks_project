"""User-facing complaint endpoints (+ admin reassign)."""
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import SERVER_IP
from app.crypto import encrypt
from app.deps import client_ip, get_db, require_roles
from app.models import Complaint, Department
from app.origin import complaint_origin
from app.routing import route_department
from app.schemas import (
    ComplaintCreate, ReassignIn, complaint_staff_view, complaint_user_view, ok,
)

router = APIRouter(prefix="/complaints", tags=["complaints"])


def _new_tracking_code(db: Session) -> str:
    while True:
        code = "SB-" + secrets.token_hex(4).upper()
        if not db.query(Complaint.id).filter(Complaint.tracking_code == code).first():
            return code


def _own_complaint(db: Session, user, complaint_id: int) -> Complaint:
    c = (
        db.query(Complaint)
        .filter(Complaint.id == complaint_id, Complaint.user_id == user.id)
        .first()
    )
    if c is None:  # someone else's complaint looks exactly like a missing one
        raise HTTPException(status_code=404, detail="Complaint not found")
    return c


@router.post("", status_code=201)
def submit_complaint(
    body: ComplaintCreate,
    request: Request,
    user=Depends(require_roles("user")),
    db: Session = Depends(get_db),
):
    dept = route_department(db, body.category)  # server-side routing
    complaint = Complaint(
        user_id=user.id,
        department_id=dept.id,
        category=body.category,
        text=body.text,
        contact_encrypted=encrypt(body.contact) if body.contact else None,
        origin=complaint_origin(client_ip(request), SERVER_IP),  # campus | outside
        tracking_code=_new_tracking_code(db),
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return ok(complaint_user_view(complaint), "Complaint submitted")


@router.get("")
def my_complaints(user=Depends(require_roles("user")), db: Session = Depends(get_db)):
    rows = (
        db.query(Complaint).filter(Complaint.user_id == user.id).order_by(Complaint.id.desc()).all()
    )
    return ok([complaint_user_view(c) for c in rows])


@router.get("/{complaint_id}")
def my_complaint(complaint_id: int, user=Depends(require_roles("user")), db: Session = Depends(get_db)):
    return ok(complaint_user_view(_own_complaint(db, user, complaint_id)))


@router.delete("/{complaint_id}")
def withdraw_complaint(
    complaint_id: int, user=Depends(require_roles("user")), db: Session = Depends(get_db)
):
    db.delete(_own_complaint(db, user, complaint_id))  # replies are deleted with it
    db.commit()
    return ok(None, "Complaint withdrawn")


@router.patch("/{complaint_id}/department")
def reassign_complaint(
    complaint_id: int,
    body: ReassignIn,
    admin=Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if db.get(Department, body.department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")
    complaint.department_id = body.department_id
    db.commit()
    db.refresh(complaint)
    return ok(complaint_staff_view(complaint), "Complaint reassigned")