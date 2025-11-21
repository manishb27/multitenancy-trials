from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.tenant import get_tenant_db, require_module
from app.models.tenant import Product
from pydantic import BaseModel
from typing import List
from uuid import UUID

router = APIRouter()

class ProductCreate(BaseModel):
    name: str
    price: int

class ProductResponse(BaseModel):
    id: UUID
    name: str
    price: int

    class Config:
        from_attributes = True

@router.post("/products", response_model=ProductResponse, dependencies=[Depends(require_module("inventory"))])
async def create_product(
    product_in: ProductCreate,
    db: AsyncSession = Depends(get_tenant_db)
):
    new_product = Product(name=product_in.name, price=product_in.price)
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)
    return new_product

@router.get("/products", response_model=List[ProductResponse], dependencies=[Depends(require_module("inventory"))])
async def list_products(
    db: AsyncSession = Depends(get_tenant_db)
):
    result = await db.execute(select(Product))
    return result.scalars().all()
