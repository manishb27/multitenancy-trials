from fastapi import Request, HTTPException, Depends
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from app.core.config import settings
from app.core.database import get_master_db
from app.models.master import Tenant
from typing import Optional

# Simple in-memory cache for tenant DB URLs to avoid creating engines repeatedly
# In production, use a proper connection pool management strategy or LRU cache
_engine_cache = {}

async def get_tenant_by_host(request: Request, db: AsyncSession = Depends(get_master_db)) -> Tenant:
    host = request.headers.get("host", "")
    # Assuming format: tenant_slug.domain.com or tenant_slug.localhost
    # If running locally on port 8000: tenant1.localhost:8000
    
    try:
        domain_parts = host.split(":")[0].split(".")
        if len(domain_parts) < 2:
             # Fallback for direct IP access or misconfigured local dev
             # For testing, we might want to allow a header override if host isn't set up
             slug = request.headers.get("X-Tenant-ID")
             if not slug:
                 raise HTTPException(status_code=400, detail="Tenant could not be resolved from Host or Headers")
        else:
            # Logic: if 3 parts (tenant.domain.com), take first. 
            # If localhost (tenant.localhost), take first.
            slug = domain_parts[0]
            
            # Exclude 'www' or 'api' if they are reserved
            if slug in ["www", "api", "localhost"]:
                 raise HTTPException(status_code=404, detail="Not a tenant subdomain")

    except Exception:
        raise HTTPException(status_code=400, detail="Invalid Host header")

    # Check Master DB
    # We need to import selectinload
    from sqlalchemy.orm import selectinload
    result = await db.execute(select(Tenant).options(selectinload(Tenant.config)).where(Tenant.slug == slug))
    tenant = result.scalars().first()

    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    if not tenant.is_active:
        raise HTTPException(status_code=403, detail="Tenant is inactive")

    return tenant

async def get_tenant_db(tenant: Tenant = Depends(get_tenant_by_host)):
    """
    Dependency that returns a session for the specific tenant's database.
    """
    db_name = tenant.db_name
    
    if db_name not in _engine_cache:
        database_url = settings.get_tenant_database_url(db_name)
        engine = create_async_engine(database_url, echo=False)
        _engine_cache[db_name] = engine
    
    engine = _engine_cache[db_name]
    
    SessionLocal = sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with SessionLocal() as session:
        yield session

def require_module(module_name: str):
    """
    Dependency factory to check if a tenant has a specific module enabled.
    """
    async def dependency(tenant: Tenant = Depends(get_tenant_by_host)):
        # We need to fetch config. Since it's a relationship, we might need to ensure it's loaded
        # Or we can just access it if lazy loading works (async requires explicit loading usually)
        # Let's assume we need to eager load or fetch it.
        # For simplicity, we'll rely on the fact that we might need to fetch it if not present.
        # Actually, let's update get_tenant_by_host to eager load config to be efficient.
        
        # Re-fetching with config for safety in this specific check if needed, 
        # but let's assume we update the query in get_tenant_by_host to use options(joinedload(Tenant.config))
        # For now, let's just check the relationship.
        
        # Note: Async ORM relationship loading can be tricky. 
        # Let's do a quick hack: check if 'config' is loaded, if not, we might fail.
        # Better approach: The `tenant` object from `get_tenant_by_host` should have config loaded.
        pass 
        
        # We will fix get_tenant_by_host to load config.
        
        if not tenant.config or module_name not in tenant.config.enabled_apps:
             raise HTTPException(status_code=403, detail=f"Module '{module_name}' is not enabled for this tenant")
        return True
        
    return dependency
