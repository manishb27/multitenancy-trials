from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_master_db
from app.schemas.master import TenantCreate, TenantResponse
from app.models.master import Tenant, TenantConfig
from app.core.config import settings
from sqlalchemy import select
import asyncpg
from app.models.tenant import TenantBase
from sqlalchemy.ext.asyncio import create_async_engine

router = APIRouter()

async def provision_tenant_db(db_name: str):
    # 1. Create Database
    # Connect to default 'postgres' db to create new db
    sys_conn = await asyncpg.connect(
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        host=settings.POSTGRES_SERVER,
        port=settings.POSTGRES_PORT,
        database=settings.POSTGRES_DB
    )
    try:
        await sys_conn.execute(f'CREATE DATABASE "{db_name}"')
    except asyncpg.DuplicateDatabaseError:
        print(f"Database {db_name} already exists, skipping creation.")
    finally:
        await sys_conn.close()

    # 2. Create Tables (Lazy Migrate)
    # Connect to the NEW database
    tenant_db_url = settings.get_tenant_database_url(db_name)
    engine = create_async_engine(tenant_db_url, echo=False)
    
    async with engine.begin() as conn:
        await conn.run_sync(TenantBase.metadata.create_all)
    
    await engine.dispose()

@router.post("/", response_model=TenantResponse)
async def create_tenant(
    tenant_in: TenantCreate, 
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_master_db)
):
    # Check if slug exists
    existing = await db.execute(select(Tenant).where(Tenant.slug == tenant_in.slug))
    if existing.scalars().first():
        raise HTTPException(status_code=400, detail="Tenant slug already exists")

    # Generate DB Name
    db_name = f"tenant_{tenant_in.slug.replace('-', '_')}"

    # Create Tenant Record
    new_tenant = Tenant(
        name=tenant_in.name,
        slug=tenant_in.slug,
        db_name=db_name,
        is_active=True
    )
    db.add(new_tenant)
    await db.flush() # Get ID

    # Create Config
    new_config = TenantConfig(
        tenant_id=new_tenant.id,
        enabled_apps=tenant_in.enabled_apps,
        settings=tenant_in.settings
    )
    db.add(new_config)
    await db.commit()
    await db.refresh(new_tenant)

    # Trigger Provisioning (using BackgroundTasks for responsiveness)
    # In a real system, this might be a queue job (Celery/Arq)
    background_tasks.add_task(provision_tenant_db, db_name)

    return new_tenant

@router.get("/", response_model=list[TenantResponse])
async def list_tenants(
    db: AsyncSession = Depends(get_master_db)
):
    result = await db.execute(select(Tenant))
    return result.scalars().all()
