"""Pydantic input models (validation) + explicit output "views".

The views are plain dict builders on purpose: a response can only contain the
fields written here, so user_id / email / contact can never leak by accident.
"""
from typing import Literal, Optional

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.crypto import decrypt
from app.routing import ALLOWED_CATEGORIES


def ok(data=None, message: str = "OK") -> dict:
    """The one success format: {"success": true, "message": ..., "data": ...}"""
    return {"success": True, "message": message, "data": jsonable_encoder(data)}


class StrictModel(BaseModel):
    # extra="forbid": unknown fields (e.g. "role", "department_id") are rejected with 400
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _password_ok(v: str) -> str:
    if len(v.encode()) > 72:  # bcrypt only uses the first 72 bytes
        raise ValueError("Password must be at most 72 bytes")
    return v


# ---------- auth ----------
class RegisterIn(StrictModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    _pw = field_validator("password")(_password_ok)

    @field_validator("email")
    @classmethod
    def _lower(cls, v: str) -> str:
        return v.lower()


class LoginIn(StrictModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def _lower(cls, v: str) -> str:
        return v.lower()


class ChangePasswordIn(StrictModel):
    old_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    _pw = field_validator("new_password")(_password_ok)


# ---------- complaints ----------
class ComplaintCreate(StrictModel):
    category: str
    text: str = Field(min_length=10, max_length=2000)
    contact: Optional[str] = Field(default=None, max_length=200)

    @field_validator("category")
    @classmethod
    def _category(cls, v: str) -> str:
        v = v.lower()
        if v not in ALLOWED_CATEGORIES:
            raise ValueError(f"category must be one of: {', '.join(ALLOWED_CATEGORIES)}")
        return v

    @field_validator("contact")
    @classmethod
    def _contact(cls, v: Optional[str]) -> Optional[str]:
        return v or None  # empty string -> no contact


class ReplyCreate(StrictModel):
    message: str = Field(min_length=1, max_length=2000)


class StatusUpdate(StrictModel):
    status: Literal["open", "in_progress", "resolved"]


class ReassignIn(StrictModel):
    department_id: int = Field(gt=0)


# ---------- admin ----------
class DepartmentCreate(StrictModel):
    name: str = Field(min_length=2, max_length=100)


class StaffCreate(StrictModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    department_id: int = Field(gt=0)

    _pw = field_validator("password")(_password_ok)

    @field_validator("email")
    @classmethod
    def _lower(cls, v: str) -> str:
        return v.lower()


# ---------- output views ----------
def user_view(u) -> dict:
    return {
        "id": u.id,
        "email": u.email,
        "role": u.role,
        "department": u.department.name if u.department else None,
    }


def reply_view(r) -> dict:
    a = r.author
    if a is not None and a.department is not None:
        sender = a.department.name
    elif a is not None and a.role == "admin":
        sender = "Admin"
    else:
        sender = "Staff"
    return {"id": r.id, "message": r.message, "from": sender, "created_at": r.created_at}


def complaint_staff_view(c) -> dict:
    """What departments and admins see: NO user_id, NO email, NO contact."""
    return {
        "id": c.id,
        "tracking_code": c.tracking_code,
        "category": c.category,
        "text": c.text,
        "status": c.status,
        "origin": c.origin,
        "department": c.department.name,
        "created_at": c.created_at,
        "replies": [reply_view(r) for r in c.replies],
    }


def complaint_user_view(c) -> dict:
    """What the owner sees: same as staff view + their own decrypted contact."""
    data = complaint_staff_view(c)
    data["contact"] = decrypt(c.contact_encrypted) if c.contact_encrypted else None
    return data