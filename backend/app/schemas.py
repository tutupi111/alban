from pydantic import BaseModel
from typing import Optional


class LoginRequest(BaseModel):
    username: str
    password: str


class UserCreate(BaseModel):
    username: str
    password: str
    display_name: str
    role: str = "member"


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


class ChildCreate(BaseModel):
    name: str
    birthday: Optional[str] = None
    sort_order: int = 0


class ChildUpdate(BaseModel):
    name: Optional[str] = None
    birthday: Optional[str] = None
    sort_order: Optional[int] = None


class AssetUpdate(BaseModel):
    child_id: Optional[str] = None
    note: Optional[str] = None
    is_favorite: Optional[bool] = None


class AlbumCreate(BaseModel):
    title: str
    description: Optional[str] = None


class AlbumUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


class EventCreate(BaseModel):
    title: str
    description: Optional[str] = None
    location_name: Optional[str] = None
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location_name: Optional[str] = None
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None


class TagCreate(BaseModel):
    name: str
    color: Optional[str] = None


class TagUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None


class AssetIdsRequest(BaseModel):
    asset_ids: list[str]


class TagNamesRequest(BaseModel):
    tags: list[str]


class ShareLinkCreate(BaseModel):
    scope_type: str
    scope_id: str
    expires_in_days: Optional[int] = 7


class ShareLinkUpdate(BaseModel):
    is_active: Optional[bool] = None


class ExportCreate(BaseModel):
    scope_type: str
    scope_id: Optional[str] = None
