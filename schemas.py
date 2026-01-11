from pydantic import BaseModel
from typing import List


class CategoryCreateSchema(BaseModel):
    name: str
    description: str


class ProductCreateSchema(BaseModel):
    name: str
    price: float
    in_stock: bool
    category_name: str


class ProductInfoSchema(BaseModel):
    name: str
    price: float


class CategoryWithProductsSchema(BaseModel):
    name: str
    description: str
    products: List[ProductInfoSchema] = []

    class Config:
        from_attributes = True


class ProductResponseSchema(BaseModel):
    name: str
    price: float
    in_stock: bool

    class Config:
        from_attributes = True