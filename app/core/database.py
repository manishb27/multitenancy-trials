from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

# Master DB Engine
master_engine = create_async_engine(settings.MASTER_DATABASE_URL, echo=False)

MasterSessionLocal = sessionmaker(
    bind=master_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

async def get_master_db():
    async with MasterSessionLocal() as session:
        yield session
