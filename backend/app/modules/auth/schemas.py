from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginIn(BaseModel):
    email: str
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokensOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    warehouse_ids: list[int] = []


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8)
    role: str = Field(pattern="^(ADMIN|MANAGER|STOREKEEPER)$")
    warehouse_ids: list[int] = []


class UserPatch(BaseModel):
    full_name: str | None = None
    is_active: bool | None = None
    warehouse_ids: list[int] | None = None
