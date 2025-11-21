import asyncio

from httpx import AsyncClient
from app.core.config import settings
from main import app
import asyncpg
from app.core.database import master_engine, Base

# We need to run this with pytest or just a script using httpx
# Let's make it a standalone script for simplicity

async def run_test_flow():
    # 1. Wait for DB to be ready
    print("Waiting for DB...")
    await asyncio.sleep(5) 
    
    # 2. Initialize Master DB
    from init_db import init_db
    try:
        await init_db()
    except Exception as e:
        print(f"Init DB failed (maybe already exists): {e}")

    # 3. Create Tables
    async with master_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    from httpx import ASGITransport
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost:8000") as ac:
        # 4. Create Tenant
        print("Creating Tenant 'acme'...")
        response = await ac.post("/master/tenants/", json={
            "name": "Acme Corp",
            "slug": "acme",
            "enabled_apps": ["inventory"],
            "settings": {"plan": "gold"}
        })
        if response.status_code != 200:
            print(f"Failed to create tenant: {response.text}")
            return
        
        tenant_data = response.json()
        print(f"Tenant Created: {tenant_data['id']}")
        
        # Wait for provisioning (TestClient usually runs background tasks, but we are using AsyncClient with Uvicorn potentially? 
        # No, AsyncClient calls app directly. Starlette BackgroundTasks run after response.
        # In AsyncClient, we might need to ensure they run. 
        # Actually, for this test, we might need to wait a bit because provision_tenant_db is async and runs in background.
        # But since we are not using TestClient (sync), but AsyncClient, the background tasks are scheduled.
        # We might need to verify if they completed.
        
        print("Waiting for provisioning...")
        await asyncio.sleep(2)

        # 5. Access Tenant API (Create Product)
        # We simulate the Host header
        print("Creating Product in 'acme' tenant...")
        response = await ac.post("/api/v1/products", json={
            "name": "Anvil",
            "price": 100
        }, headers={"Host": "acme.localhost:8000"})
        
        if response.status_code != 200:
            print(f"Failed to create product: {response.text}")
        else:
            print(f"Product Created: {response.json()}")

        # 6. List Products
        print("Listing Products...")
        response = await ac.get("/api/v1/products", headers={"Host": "acme.localhost:8000"})
        print(f"Products: {response.json()}")

        # 7. Test Isolation (Try another tenant that doesn't exist)
        print("Testing Invalid Tenant...")
        response = await ac.get("/api/v1/products", headers={"Host": "evil.localhost:8000"})
        print(f"Invalid Tenant Response: {response.status_code} (Expected 404)")

        # 8. Test Permission (Module check)
        # Create tenant without inventory
        print("Creating Tenant 'consulting' without inventory...")
        await ac.post("/master/tenants/", json={
            "name": "Consulting Inc",
            "slug": "consulting",
            "enabled_apps": ["crm"], # No inventory
            "settings": {}
        })
        await asyncio.sleep(2)
        
        print("Accessing Inventory in 'consulting'...")
        response = await ac.get("/api/v1/products", headers={"Host": "consulting.localhost:8000"})
        print(f"Permission Check: {response.status_code} (Expected 403)")
        if response.status_code == 403:
            print("Permission Check Passed!")

if __name__ == "__main__":
    asyncio.run(run_test_flow())
