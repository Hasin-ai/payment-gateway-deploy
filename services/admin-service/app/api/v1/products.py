from fastapi import APIRouter, Depends, HTTPException, Query, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import Optional, List

from app.core.database import get_db
from app.services.product_service import ProductService
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
    ProductCategoryCreate, ProductCategoryUpdate, ProductCategoryResponse,
    ProductSearchQuery, InventoryUpdate
)
from app.models.product import ProductStatus
from app.utils.auth import require_admin
from app.utils.response import SuccessResponse

router = APIRouter()

# Product endpoints
@router.post("/", response_model=SuccessResponse[ProductResponse])
async def create_product(
    product_data: ProductCreate,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a new product"""
    product_service = ProductService(db)
    try:
        product = await product_service.create_product(product_data)
        return SuccessResponse(
            message="Product created successfully",
            data=product
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=SuccessResponse[ProductListResponse])
async def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    status: Optional[ProductStatus] = Query(None),
    is_featured: Optional[bool] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    in_stock: Optional[bool] = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """List products with filtering and pagination"""
    product_service = ProductService(db)
    
    search_query = ProductSearchQuery(
        q=search,
        category_id=category_id,
        status=status,
        is_featured=is_featured,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order
    )
    
    products = await product_service.list_products(search_query)
    
    return SuccessResponse(
        message="Products retrieved successfully",
        data=products
    )

@router.get("/{product_id}", response_model=SuccessResponse[ProductResponse])
async def get_product(
    product_id: int,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get product details by ID"""
    product_service = ProductService(db)
    product = await product_service.get_product_by_id(product_id)
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return SuccessResponse(
        message="Product details retrieved successfully",
        data=product
    )

@router.put("/{product_id}", response_model=SuccessResponse[ProductResponse])
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update product information"""
    product_service = ProductService(db)
    try:
        product = await product_service.update_product(product_id, product_data)
        return SuccessResponse(
            message="Product updated successfully",
            data=product
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{product_id}")
async def delete_product(
    product_id: int,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Delete product (soft delete by setting status to discontinued)"""
    product_service = ProductService(db)
    try:
        await product_service.delete_product(product_id)
        return SuccessResponse(
            message="Product deleted successfully",
            data={"product_id": product_id, "status": "deleted"}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/{product_id}/inventory", response_model=SuccessResponse[ProductResponse])
async def update_inventory(
    product_id: int,
    inventory_data: InventoryUpdate,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update product inventory"""
    product_service = ProductService(db)
    try:
        product = await product_service.update_inventory(product_id, inventory_data.quantity, inventory_data.reason)
        return SuccessResponse(
            message="Inventory updated successfully",
            data=product
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{product_id}/images")
async def upload_product_image(
    product_id: int,
    image: UploadFile = File(...),
    is_featured: bool = False,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Upload product image"""
    product_service = ProductService(db)
    try:
        image_url = await product_service.upload_product_image(product_id, image, is_featured)
        return SuccessResponse(
            message="Image uploaded successfully",
            data={"image_url": image_url}
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# Category endpoints
@router.post("/categories", response_model=SuccessResponse[ProductCategoryResponse])
async def create_category(
    category_data: ProductCategoryCreate,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a new product category"""
    product_service = ProductService(db)
    try:
        category = await product_service.create_category(category_data)
        return SuccessResponse(
            message="Category created successfully",
            data=category
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/categories", response_model=SuccessResponse[List[ProductCategoryResponse]])
async def list_categories(
    include_inactive: bool = Query(False),
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """List all product categories"""
    product_service = ProductService(db)
    categories = await product_service.list_categories(include_inactive)
    
    return SuccessResponse(
        message="Categories retrieved successfully",
        data=categories
    )

@router.get("/categories/{category_id}", response_model=SuccessResponse[ProductCategoryResponse])
async def get_category(
    category_id: int,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get category details by ID"""
    product_service = ProductService(db)
    category = await product_service.get_category_by_id(category_id)
    
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    return SuccessResponse(
        message="Category details retrieved successfully",
        data=category
    )

@router.put("/categories/{category_id}", response_model=SuccessResponse[ProductCategoryResponse])
async def update_category(
    category_id: int,
    category_data: ProductCategoryUpdate,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update category information"""
    product_service = ProductService(db)
    try:
        category = await product_service.update_category(category_id, category_data)
        return SuccessResponse(
            message="Category updated successfully",
            data=category
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/categories/{category_id}")
async def delete_category(
    category_id: int,
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Delete category (soft delete by setting is_active to False)"""
    product_service = ProductService(db)
    try:
        await product_service.delete_category(category_id)
        return SuccessResponse(
            message="Category deleted successfully",
            data={"category_id": category_id, "status": "deleted"}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/statistics/overview", response_model=SuccessResponse[dict])
async def get_product_statistics(
    current_user = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get product statistics for dashboard"""
    product_service = ProductService(db)
    stats = await product_service.get_product_statistics()
    
    return SuccessResponse(
        message="Product statistics retrieved successfully",
        data=stats
    )
