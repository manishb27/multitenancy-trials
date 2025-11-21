import uuid
from sqlalchemy import Column, String, Boolean, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base

class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False, index=True) # subdomain
    db_name = Column(String, unique=True, nullable=False)
    is_active = Column(Boolean, default=True)
    
    config = relationship("TenantConfig", back_populates="tenant", uselist=False, cascade="all, delete-orphan")

class TenantConfig(Base):
    __tablename__ = "tenant_configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    enabled_apps = Column(JSON, default=list) # e.g. ["crm", "inventory"]
    settings = Column(JSON, default=dict) # General info, payment info etc.

    tenant = relationship("Tenant", back_populates="config")
