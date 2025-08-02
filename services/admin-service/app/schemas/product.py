from pydantic import BaseModel, field_validator, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from app.models.product import ProductStatus

class ProductCategoryBase(BaseModel):
    name: str = Field(..., max_length=255)
    slug: str = Field(..., max_length=255)
    description: Optional[str] = None
    parent_id: Optional[int] = None
    image_url: Optional[str] = None
    is_active: bool = True
    sort_order: int = 0
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None

class ProductCategoryCreate(ProductCategoryBase):
    pass

class ProductCategoryUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    parent_id: Optional[int] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None

class ProductCategoryResponse(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str]
    parent_id: Optional[int]
    image_url: Optional[str]
    is_active: bool
    sort_order: int
    meta_title: Optional[str]
    meta_description: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ProductBase(BaseModel):
    name: str = Field(..., max_length=255)
    slug: str = Field(..., max_length=255)
    description: Optional[str] = None
    short_description: Optional[str] = None
    sku: str = Field(..., max_length=100)
    price: Decimal = Field(..., gt=0)
    compare_price: Optional[Decimal] = Field(None, gt=0)
    cost_price: Optional[Decimal] = Field(None, gt=0)
    inventory_quantity: int = 0
    track_quantity: bool = True
    continue_selling_when_out_of_stock: bool = False
    weight: Optional[Decimal] = None
    width: Optional[Decimal] = None
    height: Optional[Decimal] = None
    length: Optional[Decimal] = None
    status: ProductStatus = ProductStatus.ACTIVE
    is_featured: bool = False
    is_digital: bool = False
    requires_shipping: bool = True
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    featured_image: Optional[str] = None
    gallery_images: Optional[str] = None  # JSON string
    category_id: Optional[int] = None

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    short_description: Optional[str] = None
    sku: Optional[str] = None
    price: Optional[Decimal] = None
    compare_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    inventory_quantity: Optional[int] = None
    track_quantity: Optional[bool] = None
    continue_selling_when_out_of_stock: Optional[bool] = None
    weight: Optional[Decimal] = None
    width: Optional[Decimal] = None
    height: Optional[Decimal] = None
    length: Optional[Decimal] = None
    status: Optional[ProductStatus] = None
    is_featured: Optional[bool] = None
    is_digital: Optional[bool] = None
    requires_shipping: Optional[bool] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    featured_image: Optional[str] = None
    gallery_images: Optional[str] = None
    category_id: Optional[int] = None

class ProductResponse(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str]
    short_description: Optional[str]
    sku: str
    price: Decimal
    compare_price: Optional[Decimal]
    cost_price: Optional[Decimal]
    inventory_quantity: int
    track_quantity: bool
    continue_selling_when_out_of_stock: bool
    weight: Optional[Decimal]
    width: Optional[Decimal]
    height: Optional[Decimal]
    length: Optional[Decimal]
    status: ProductStatus
    is_featured: bool
    is_digital: bool
    requires_shipping: bool
    meta_title: Optional[str]
    meta_description: Optional[str]
    featured_image: Optional[str]
    gallery_images: Optional[str]
    category_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    category: Optional[ProductCategoryResponse]
    
    class Config:
        from_attributes = True

class ProductListResponse(BaseModel):
    products: List[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class ProductSearchQuery(BaseModel):
    q: Optional[str] = None  # Search term
    category_id: Optional[int] = None
    status: Optional[ProductStatus] = None
    is_featured: Optional[bool] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    in_stock: Optional[bool] = None
    page: int = 1
    page_size: int = 20
    sort_by: str = "created_at"
    sort_order: str = "desc"
    
    @field_validator("sort_by")
    @classmethod
    def validate_sort_by(cls, v):
        allowed_fields = ["name", "price", "created_at", "updated_at", "inventory_quantity"]
        if v not in allowed_fields:
            raise ValueError(f"sort_by must be one of: {allowed_fields}")
        return v
    
    @field_validator("sort_order")
    @classmethod
    def validate_sort_order(cls, v):
        if v not in ["asc", "desc"]:
            raise ValueError("sort_order must be 'asc' or 'desc'")
        return v

class InventoryUpdate(BaseModel):
    quantity: int
    reason: Optional[str] = None
