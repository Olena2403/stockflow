from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import AppError, forbidden
from app.core.security import decode_token
from app.modules.auth.models import User, UserWarehouse

bearer = HTTPBearer(auto_error=False)


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if cred is None:
        raise AppError(401, "UNAUTHORIZED", "Потрібна автентифікація")
    data = decode_token(cred.credentials, "access")
    if data is None:
        raise AppError(401, "TOKEN_INVALID", "Токен недійсний або прострочений")
    user = db.get(User, int(data["sub"]))
    if user is None or not user.is_active:
        raise AppError(401, "USER_BLOCKED", "Обліковий запис заблоковано")
    return user


def require_roles(*roles: str):
    def checker(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise forbidden()
        return user

    return checker


def allowed_warehouses(db: Session, user: User) -> set[int] | None:
    """None – доступ до всіх складів; інакше – множина id закріплених складів."""
    if user.role in ("ADMIN", "MANAGER"):
        return None
    return set(db.scalars(select(UserWarehouse.warehouse_id).where(UserWarehouse.user_id == user.id)))


def require_warehouse(db: Session, user: User, warehouse_id: int) -> None:
    allowed = allowed_warehouses(db, user)
    if allowed is not None and warehouse_id not in allowed:
        raise forbidden("WAREHOUSE_FORBIDDEN", "Склад не закріплено за вами")
