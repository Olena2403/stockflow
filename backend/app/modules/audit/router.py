from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.audit.models import AuditLog
from app.modules.auth.interfaces import User, require_roles

router = APIRouter(tags=["audit"])


class AuditOut(BaseModel):
    id: int
    created_at: datetime
    user_id: int | None
    user_name: str | None
    action: str
    path: str
    status: int


@router.get("/audit", response_model=list[AuditOut])
def audit(limit: int = 200, db: Session = Depends(get_db), _: User = Depends(require_roles("ADMIN"))):
    rows = db.execute(
        select(AuditLog, User.full_name)
        .outerjoin(User, User.id == AuditLog.user_id)
        .order_by(AuditLog.id.desc())
        .limit(min(limit, 1000))
    ).all()
    return [
        AuditOut(
            id=a.id,
            created_at=a.created_at,
            user_id=a.user_id,
            user_name=n,
            action=a.action,
            path=a.path,
            status=a.status,
        )
        for a, n in rows
    ]
