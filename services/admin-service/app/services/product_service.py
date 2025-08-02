from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, desc, asc
from typing import List, Optional, Dict, Any
from datetime import datetime
import os
import uuid
from decimal import Decimal

from app.models.product import Product, ProductCategory, ProductStatus
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
    ProductCategoryCreate, ProductCategoryUpdate, ProductCategoryResponse,
    ProductSearchQuery, InventoryUpdate
)
from app.core.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

class ProductService:
    def __init__(self, db: Session):
        self.db = db
    
    # Product CRUD Operations
    async def create_product(self, product_data: ProductCreate) -> ProductResponse:
        """Create a new product"""
        # Check if SKU already exists
        existing_product = self.db.query(Product).filter(Product.sku == product_data.sku).first()
        if existing_product:
            raise ValueError(f"Product with SKU '{product_data.sku}' already exists")
        
        # Check if slug already exists
        existing_slug = self.db.query(Product).filter(Product.slug == product_data.slug).first()
        if existing_slug:
            raise ValueError(f"Product with slug '{product_data.slug}' already exists")
        
        # Create product
        product = Product(**product_data.dict())
        
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        
        return ProductResponse.from_orm(product)
    
    async def get_product_by_id(self, product_id: int) -> Optional[ProductResponse]:
        """Get product by ID"""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None
        return ProductResponse.from_orm(product)
    
    async def get_product_by_sku(self, sku: str) -> Optional[Product]:
        """Get product by SKU"""
        return self.db.query(Product).filter(Product.sku == sku).first()
    
    async def update_product(self, product_id: int, product_data: ProductUpdate) -> ProductResponse:
        """Update product information"""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError("Product not found")
        
        # Check for SKU conflicts if SKU is being updated
        if product_data.sku and product_data.sku != product.sku:
            existing_sku = self.db.query(Product).filter(
                and_(Product.sku == product_data.sku, Product.id != product_id)
            ).first()
            if existing_sku:
                raise ValueError(f"Product with SKU '{product_data.sku}' already exists")
        
        # Check for slug conflicts if slug is being updated
        if product_data.slug and product_data.slug != product.slug:
            existing_slug = self.db.query(Product).filter(
                and_(Product.slug == product_data.slug, Product.id != product_id)
            ).first()
            if existing_slug:
                raise ValueError(f"Product with slug '{product_data.slug}' already exists")
        
        # Update fields
        update_data = product_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(product, field):
                setattr(product, field, value)
        
        product.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(product)
        
        return ProductResponse.from_orm(product)
    
    async def list_products(self, search_query: ProductSearchQuery) -> ProductListResponse:
        """List products with filtering and pagination"""
        query = self.db.query(Product)
        
        # Apply filters
        if search_query.q:
            search_filter = or_(
                Product.name.ilike(f"%{search_query.q}%"),
                Product.description.ilike(f"%{search_query.q}%"),
                Product.sku.ilike(f"%{search_query.q}%")
            )
            query = query.filter(search_filter)
        
        if search_query.category_id:
            query = query.filter(Product.category_id == search_query.category_id)
        
        if search_query.status:
            query = query.filter(Product.status == search_query.status)
        
        if search_query.is_featured is not None:
            query = query.filter(Product.is_featured == search_query.is_featured)
        
        if search_query.min_price is not None:
            query = query.filter(Product.price >= search_query.min_price)
        
        if search_query.max_price is not None:
            query = query.filter(Product.price <= search_query.max_price)
        
        if search_query.in_stock is not None:
            if search_query.in_stock:
                query = query.filter(Product.inventory_quantity > 0)
            else:
                query = query.filter(Product.inventory_quantity == 0)
        
        # Apply sorting
        sort_field = getattr(Product, search_query.sort_by, Product.created_at)
        if search_query.sort_order == "desc":
            query = query.order_by(desc(sort_field))
        else:
            query = query.order_by(asc(sort_field))
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (search_query.page - 1) * search_query.page_size
        products = query.offset(offset).limit(search_query.page_size).all()
        
        total_pages = (total + search_query.page_size - 1) // search_query.page_size
        
        return ProductListResponse(
            products=[ProductResponse.from_orm(product) for product in products],
            total=total,
            page=search_query.page,
            page_size=search_query.page_size,
            total_pages=total_pages
        )
    
    async def delete_product(self, product_id: int) -> bool:
        """Delete product (soft delete by setting status to discontinued)"""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError("Product not found")
        
        product.status = ProductStatus.DISCONTINUED
        product.updated_at = datetime.utcnow()
        
        self.db.commit()
        return True
    
    # Inventory Management
    async def update_inventory(self, product_id: int, quantity: int, reason: Optional[str] = None) -> ProductResponse:
        """Update product inventory"""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError("Product not found")
        
        old_quantity = product.inventory_quantity
        product.inventory_quantity = quantity
        product.updated_at = datetime.utcnow()
        
        # Update status based on inventory
        if quantity == 0 and product.track_quantity:
            product.status = ProductStatus.OUT_OF_STOCK
        elif product.status == ProductStatus.OUT_OF_STOCK and quantity > 0:
            product.status = ProductStatus.ACTIVE
        
        self.db.commit()
        self.db.refresh(product)
        
        # Log inventory change
        logger.info(f"Inventory updated for product {product_id}: {old_quantity} -> {quantity}. Reason: {reason}")
        
        return ProductResponse.from_orm(product)
    
    async def adjust_inventory(self, product_id: int, adjustment: int, reason: Optional[str] = None) -> ProductResponse:
        """Adjust product inventory by a relative amount"""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError("Product not found")
        
        new_quantity = max(0, product.inventory_quantity + adjustment)
        return await self.update_inventory(product_id, new_quantity, reason)
    
    # Image Management
    async def upload_product_image(self, product_id: int, image_file, is_featured: bool = False) -> str:
        """Upload product image and return URL"""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError("Product not found")
        
        # Generate unique filename
        file_extension = image_file.filename.split('.')[-1]
        filename = f"product_{product_id}_{uuid.uuid4().hex}.{file_extension}"
        
        # Create uploads directory if it doesn't exist
        upload_dir = os.path.join("uploads", "products")
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file
        file_path = os.path.join(upload_dir, filename)
        with open(file_path, "wb") as buffer:
            content = await image_file.read()
            buffer.write(content)
        
        # Generate URL (this would typically be a CDN URL in production)
        image_url = f"/uploads/products/{filename}"
        
        # Update product with image URL
        if is_featured:
            product.featured_image = image_url
        else:
            # Add to gallery images (JSON array)
            import json
            gallery_images = json.loads(product.gallery_images) if product.gallery_images else []
            gallery_images.append(image_url)
            product.gallery_images = json.dumps(gallery_images)
        
        product.updated_at = datetime.utcnow()
        self.db.commit()
        
        return image_url
    
    # Category CRUD Operations
    async def create_category(self, category_data: ProductCategoryCreate) -> ProductCategoryResponse:
        """Create a new product category"""
        # Check if slug already exists
        existing_category = self.db.query(ProductCategory).filter(
            ProductCategory.slug == category_data.slug
        ).first()
        if existing_category:
            raise ValueError(f"Category with slug '{category_data.slug}' already exists")
        
        # Validate parent category exists if specified
        if category_data.parent_id:
            parent = self.db.query(ProductCategory).filter(
                ProductCategory.id == category_data.parent_id
            ).first()
            if not parent:
                raise ValueError("Parent category not found")
        
        category = ProductCategory(**category_data.dict())
        
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        
        return ProductCategoryResponse.from_orm(category)
    
    async def get_category_by_id(self, category_id: int) -> Optional[ProductCategoryResponse]:
        """Get category by ID"""
        category = self.db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
        if not category:
            return None
        return ProductCategoryResponse.from_orm(category)
    
    async def update_category(self, category_id: int, category_data: ProductCategoryUpdate) -> ProductCategoryResponse:
        """Update category information"""
        category = self.db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
        if not category:
            raise ValueError("Category not found")
        
        # Check for slug conflicts if slug is being updated
        if category_data.slug and category_data.slug != category.slug:
            existing_slug = self.db.query(ProductCategory).filter(
                and_(ProductCategory.slug == category_data.slug, ProductCategory.id != category_id)
            ).first()
            if existing_slug:
                raise ValueError(f"Category with slug '{category_data.slug}' already exists")
        
        # Validate parent category if being updated
        if category_data.parent_id and category_data.parent_id != category.parent_id:
            if category_data.parent_id == category_id:
                raise ValueError("Category cannot be its own parent")
            
            parent = self.db.query(ProductCategory).filter(
                ProductCategory.id == category_data.parent_id
            ).first()
            if not parent:
                raise ValueError("Parent category not found")
        
        # Update fields
        update_data = category_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(category, field):
                setattr(category, field, value)
        
        category.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(category)
        
        return ProductCategoryResponse.from_orm(category)
    
    async def list_categories(self, include_inactive: bool = False) -> List[ProductCategoryResponse]:
        """List all product categories"""
        query = self.db.query(ProductCategory)
        
        if not include_inactive:
            query = query.filter(ProductCategory.is_active == True)
        
        categories = query.order_by(ProductCategory.sort_order, ProductCategory.name).all()
        
        return [ProductCategoryResponse.from_orm(category) for category in categories]
    
    async def delete_category(self, category_id: int) -> bool:
        """Delete category (soft delete by setting is_active to False)"""
        category = self.db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
        if not category:
            raise ValueError("Category not found")
        
        # Check if category has products
        products_count = self.db.query(Product).filter(Product.category_id == category_id).count()
        if products_count > 0:
            raise ValueError(f"Cannot delete category with {products_count} products. Move products to another category first.")
        
        # Check if category has subcategories
        subcategories_count = self.db.query(ProductCategory).filter(
            ProductCategory.parent_id == category_id
        ).count()
        if subcategories_count > 0:
            raise ValueError(f"Cannot delete category with {subcategories_count} subcategories.")
        
        category.is_active = False
        category.updated_at = datetime.utcnow()
        
        self.db.commit()
        return True
    
    # Statistics
    async def get_product_statistics(self) -> Dict[str, Any]:
        """Get product statistics for dashboard"""
        total_products = self.db.query(Product).count()
        active_products = self.db.query(Product).filter(Product.status == ProductStatus.ACTIVE).count()
        out_of_stock = self.db.query(Product).filter(Product.status == ProductStatus.OUT_OF_STOCK).count()
        featured_products = self.db.query(Product).filter(Product.is_featured == True).count()
        
        # Products by category
        category_stats = self.db.query(
            ProductCategory.name, func.count(Product.id)
        ).join(Product, ProductCategory.id == Product.category_id, isouter=True).group_by(
            ProductCategory.id, ProductCategory.name
        ).all()
        
        # Products by status
        status_stats = self.db.query(
            Product.status, func.count(Product.id)
        ).group_by(Product.status).all()
        
        # Average price
        avg_price_result = self.db.query(func.avg(Product.price)).scalar()
        avg_price = float(avg_price_result) if avg_price_result else 0
        
        # Total inventory value
        inventory_value = self.db.query(
            func.sum(Product.price * Product.inventory_quantity)
        ).scalar()
        inventory_value = float(inventory_value) if inventory_value else 0
        
        return {
            "total_products": total_products,
            "active_products": active_products,
            "out_of_stock": out_of_stock,
            "featured_products": featured_products,
            "average_price": avg_price,
            "total_inventory_value": inventory_value,
            "products_by_category": {name: count for name, count in category_stats},
            "products_by_status": {status.value: count for status, count in status_stats}
        }
