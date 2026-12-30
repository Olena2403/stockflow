from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, not_found
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.modules.auth.models import User, UserWarehouse
from app.modules.auth.schemas import TokensOut, UserCreate, UserOut, UserPatch


def _tokens(user: User) -> TokensOut:
    return TokensOut(
        access_token=create_token(user.id, user.role, "access"),
        refresh_token=create_token(user.id, user.role, "refresh"),
    )


def login(db: Session, email: str, password: str) -> TokensOut:
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    if user is None or not verify_password(password, user.password_hash):
        raise AppError(401, "INVALID_CREDENTIALS", "Неправильна пошта або пароль")
    if not user.is_active:
        raise AppError(401, "USER_BLOCKED", "Обліковий запис заблоковано")
    return _tokens(user)


def refresh(db: Session, token: str) -> TokensOut:
    data = decode_token(token, "refresh")
    user = db.get(User, int(data["sub"])) if data else None
    if user is None or not user.is_active:
        raise AppError(401, "TOKEN_INVALID", "Токен оновлення недійсний")
    return _tokens(user)


def to_out(db: Session, user: User) -> UserOut:
    out = UserOut.model_validate(user)
    out.warehouse_ids = sorted(db.scalars(select(UserWarehouse.warehouse_id).where(UserWarehouse.user_id == user.id)))
    return out


def _set_warehouses(db: Session, user: User, ids: list[int]) -> None:
    db.execute(delete(UserWarehouse).where(UserWarehouse.user_id == user.id))
    for wid in sorted(set(ids)):
        db.add(UserWarehouse(user_id=user.id, warehouse_id=wid))


def create_user(db: Session, data: UserCreate) -> User:
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise AppError(409, "EMAIL_TAKEN", "Користувач з такою поштою вже існує")
    user = User(email=email, full_name=data.full_name, password_hash=hash_password(data.password), role=data.role)
    db.add(user)
    db.flush()
    _set_warehouses(db, user, data.warehouse_ids)
    db.commit()
    return user


def patch_user(db: Session, user_id: int, data: UserPatch) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("Користувача")
    values = data.model_dump(exclude_unset=True)
    ids = values.pop("warehouse_ids", None)
    for k, v in values.items():
        setattr(user, k, v)
    if ids is not None:
        _set_warehouses(db, user, ids)
    db.commit()
    return user
