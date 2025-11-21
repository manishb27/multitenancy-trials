from pydantic import BaseModel
from typing import List, Optional
from uuid import UUID

class TenantCreate(BaseModel):
    name: str
    slug: str
    enabled_apps: List[str] = []
    settings: dict = {}

class TenantResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    db_name: str
    is_active: bool

    class Config:
        from_attributes = True
