"""ORM models. All queries go through SQLAlchemy, never string-built SQL."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False, default="user")  # user | department | admin
    # null for normal users and admins
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)

    department = relationship("Department")


class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False, index=True)
    category = Column(String(30), nullable=False)
    text = Column(Text, nullable=False)
    contact_encrypted = Column(Text, nullable=True)  # Fernet token
    status = Column(String(20), nullable=False, default="open")  # open | in_progress | resolved
    origin = Column(String(10), nullable=False)  # campus | outside
    tracking_code = Column(String(20), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    department = relationship("Department")
    replies = relationship(
        "Reply", cascade="all, delete-orphan", order_by="Reply.id", back_populates="complaint"
    )


class Reply(Base):
    __tablename__ = "replies"
    id = Column(Integer, primary_key=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    complaint = relationship("Complaint", back_populates="replies")
    author = relationship("User")


class AuditLog(Base):
    """complaint_id is deliberately NOT a foreign key: the audit trail must
    survive even if the user withdraws (deletes) the complaint."""
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(50), nullable=False)
    complaint_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"
    jti = Column(String(64), primary_key=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)


class LoginAttempt(Base):
    __tablename__ = "login_attempts"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), nullable=False, index=True)
    ip = Column(String(64), nullable=False)
    success = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)