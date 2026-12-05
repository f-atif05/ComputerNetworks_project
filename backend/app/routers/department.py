"""Department staff: own inbox, replies, status changes. Identity is always stripped."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.deps import get_db, require_roles
from app.models import Complaint, Reply
from app.schemas import ReplyCreate, StatusUpdate, complaint_staff_view, ok, reply_view

router = APIRouter(tags=["department"])


def _my_dept_complaint(db: Session, staff, complaint_id: int) -> Complaint:
    c = db.get(Complaint, complaint_id)
    # Another department's complaint looks exactly like a missing one (404, no leak)
    if c is None or c.department_id != staff.department_id:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return c


@router.get("/department/complaints")
def department_inbox(staff=Depends(require_roles("department")), db: Session = Depends(get_db)):
    rows = (
        db.query(Complaint)
        .filter(Complaint.department_id == staff.department_id)
        .order_by(Complaint.id.desc())
        .all()
    )
    return ok([complaint_staff_view(c) for c in rows])


@router.post("/complaints/{complaint_id}/replies", status_code=201)
def reply_to_complaint(
    complaint_id: int,
    body: ReplyCreate,
    staff=Depends(require_roles("department")),
    db: Session = Depends(get_db),
):
    complaint = _my_dept_complaint(db, staff, complaint_id)
    reply = Reply(complaint_id=complaint.id, author_id=staff.id, message=body.message)
    db.add(reply)
    if complaint.status == "open":  # first reply moves it to in_progress
        complaint.status = "in_progress"
    db.commit()
    db.refresh(reply)
    return ok(reply_view(reply), "Reply sent")


@router.patch("/complaints/{complaint_id}/status")
def change_status(
    complaint_id: int,
    body: StatusUpdate,
    staff=Depends(require_roles("department")),
    db: Session = Depends(get_db),
):
    complaint = _my_dept_complaint(db, staff, complaint_id)
    complaint.status = body.status
    db.commit()
    db.refresh(complaint)
    return ok(complaint_staff_view(complaint), "Status updated")