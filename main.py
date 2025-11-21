from fastapi import FastAPI
from app.api.v1.master import tenants as master_tenants
from app.api.v1.tenant import items as tenant_items
from app.api.v1.tenant import users as tenant_users
from app.core.database import master_engine, Base
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Master DB tables
    async with master_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(title="Multi-Tenant SaaS", lifespan=lifespan)

# Master Routes (e.g. admin.saas.com or /api/master)
# For simplicity, we mount them under /master
app.include_router(master_tenants.router, prefix="/master/tenants", tags=["Master"])

# Tenant Routes (e.g. tenant.saas.com)
# These will be available on ALL domains, but the middleware will reject if tenant is invalid
app.include_router(tenant_items.router, prefix="/api/v1", tags=["Tenant Items"])
app.include_router(tenant_users.router, prefix="/api/v1", tags=["Tenant Users"])

@app.get("/")
async def root():
    return {
        "message": "Welcome to the Multi-Tenant SaaS Platform",
        "instructions": "Use /master/tenants to create a tenant. Then access /api/v1/products via tenant subdomain."
    }
