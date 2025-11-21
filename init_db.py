import asyncio
import asyncpg
from app.core.config import settings

async def init_db():
    print("Connecting to system database...")
    conn = await asyncpg.connect(
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        host=settings.POSTGRES_SERVER,
        port=settings.POSTGRES_PORT,
        database="postgres"
    )
    
    try:
        print(f"Creating master database '{settings.POSTGRES_DB}'...")
        await conn.execute(f'CREATE DATABASE "{settings.POSTGRES_DB}"')
        print("Master database created.")
    except asyncpg.DuplicateDatabaseError:
        print("Master database already exists.")
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(init_db())
