"""Health + whoami (the 'same idea inside the backend' part)."""
import socket

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import SERVER_IP
from app.deps import client_ip, get_db
from app.origin import classify, complaint_origin
from app.schemas import ok

router = APIRouter(tags=["system"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))  # constant query, no user input involved
        database = True
    except Exception:  # noqa: BLE001
        database = False
    # IP comes from .env, NOT gethostbyname() (that returns 127.0.1.1 on Ubuntu)
    return ok({"hostname": socket.gethostname(), "ip": SERVER_IP, "database": database})



@router.get("/whoami")
def whoami(request: Request):
    ip = client_ip(request)
    real_ip = request.headers.get("x-real-ip")
    xff = request.headers.get("x-forwarded-for")

    print(f"whoami: client={ip} x-real-ip={real_ip} x-forwarded-for={xff}", flush=True)

    return ok(
        {
            "client_ip": ip,
            "server_ip": SERVER_IP,
            "origin": classify(ip, SERVER_IP).lower(),
            "complaint_tag": complaint_origin(ip, SERVER_IP),
            "x_real_ip": real_ip,
            "x_forwarded_for": xff,
        }
    )
