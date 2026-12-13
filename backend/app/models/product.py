"""
Product Model
"""
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlmodel import Field, Relationship, SQLModel, Column, JSON
from app.core.time_utils import utcnow

if TYPE_CHECKING:
    from app.models.brand import Brand
    from app.models.cart import CartItem
    from app.models.category import Category
    from app.models.wishlist import WishlistItem
    from app.models.user import User


class ProductBase(SQLModel):
    """Product base fields."""
    name: str = Field(max_length=255)
    slug: str = Field(unique=True, index=True, max_length=255)
    sku: str = Field(index=True, max_length=100)  # HSN code — not unique, same code can be shared across products
    description: Optional[str] = Field(default=None)
    short_description: Optional[str] = Field(default=None)
    mrp: Decimal = Field(max_digits=10, decimal_places=2)
    selling_price: Decimal = Field(max_digits=10, decimal_places=2)
    b2b_price: Optional[Decimal] = Field(default=None, max_digits=10, decimal_places=2)
    stock_quantity: int = Field(default=0)
    min_order_quantity: int = Field(default=1)
    gst_percentage: int = Field(default=18)
    unit: str = Field(default="pcs", max_length=50)
    is_active: bool = Field(default=True)
    is_featured: bool = Field(default=False)
    is_discounted_featured: bool = Field(default=False)  # Admin-curated: show in Live Discounts on home page
    image_url: Optional[str] = Field(default=None, max_length=500)
    # Seller attribution
    seller_id: Optional[UUID] = Field(default=None, foreign_key="users.id")
    seller_name: Optional[str] = Field(default="Pranjay", max_length=255)
    
    # Parent product (for variants)
    parent_id: Optional[UUID] = Field(default=None, foreign_key="products.id")


class Product(ProductBase, table=True):
    """Product database model."""
    __tablename__ = "products"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    category_id: Optional[UUID] = Field(default=None, foreign_key="categories.id")
    brand_id: Optional[UUID] = Field(default=None, foreign_key="brands.id")
    attributes: dict = Field(default={}, sa_column=Column(JSON))
    # Multi-category support: JSON array of category UUIDs
    category_ids: list = Field(default=[], sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    
    # Relationships
    category: Optional["Category"] = Relationship(back_populates="products")
    brand: Optional["Brand"] = Relationship(back_populates="products")
    images: list["ProductImage"] = Relationship(back_populates="product")
    cart_items: list["CartItem"] = Relationship(back_populates="product")
    wishlist_items: list["WishlistItem"] = Relationship(back_populates="product")


class ProductImageBase(SQLModel):
    """Product image base fields."""
    image_url: str = Field(max_length=500)
    alt_text: Optional[str] = Field(default=None, max_length=255)
    sort_order: int = Field(default=0)
    is_primary: bool = Field(default=False)


class ProductImage(ProductImageBase, table=True):
    """Product image database model."""
    __tablename__ = "product_images"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    product_id: UUID = Field(foreign_key="products.id")
    created_at: datetime = Field(default_factory=utcnow)
    
    # Relationships
    product: "Product" = Relationship(back_populates="images")


class ProductCreate(SQLModel):
    """Schema for creating product."""
    name: str
    slug: str
    sku: str
    description: Optional[str] = None
    short_description: Optional[str] = None
    mrp: Decimal
    selling_price: Decimal
    b2b_price: Optional[Decimal] = None
    stock_quantity: int = 0
    min_order_quantity: int = 1
    gst_percentage: int = 18
    category_id: Optional[UUID] = None
    category_ids: list[str] = []
    brand_id: Optional[UUID] = None
    unit: str = "pcs"
    attributes: dict = {}
    is_featured: bool = False
    is_discounted_featured: bool = False
    parent_id: Optional[UUID] = None
    # Seller attribution — set by the router based on current_user
    seller_id: Optional[UUID] = None
    seller_name: Optional[str] = "Pranjay"


class ProductUpdate(SQLModel):
    """Schema for updating product."""
    name: Optional[str] = None
    slug: Optional[str] = None
    sku: Optional[str] = None
    description: Optional[str] = None
    short_description: Optional[str] = None
    mrp: Optional[Decimal] = None
    selling_price: Optional[Decimal] = None
    b2b_price: Optional[Decimal] = None
    stock_quantity: Optional[int] = None
    min_order_quantity: Optional[int] = None
    gst_percentage: Optional[int] = None
    category_id: Optional[UUID] = None
    category_ids: Optional[list[str]] = None
    brand_id: Optional[UUID] = None
    unit: Optional[str] = None
    attributes: Optional[dict] = None
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None
    is_discounted_featured: Optional[bool] = None
    parent_id: Optional[UUID] = None


class ProductImageRead(ProductImageBase):
    """Schema for reading product image."""
    id: UUID
    product_id: UUID


class ProductRead(ProductBase):
    """Schema for reading product."""
    id: UUID
    category_id: Optional[UUID]
    category_ids: list[str] = []
    brand_id: Optional[UUID]
    attributes: dict
    created_at: datetime
    updated_at: datetime
    images: list[ProductImageRead] = []
    seller_id: Optional[UUID] = None
    seller_name: Optional[str] = "Pranjay"
    seller_gst_number: Optional[str] = None
    parent_id: Optional[UUID] = None
    is_discounted_featured: bool = False


class ProductListRead(SQLModel):
    """Schema for product listing (lighter)."""
    id: UUID
    name: str
    slug: str
    sku: str
    short_description: Optional[str]
    mrp: Decimal
    selling_price: Decimal
    b2b_price: Optional[Decimal]
    stock_quantity: int
    gst_percentage: int = 18
    is_featured: bool
    is_discounted_featured: bool = False
    category_id: Optional[UUID] = None
    category_ids: list[str] = []
    image_url: Optional[str] = None
    primary_image: Optional[str] = None
    seller_id: Optional[UUID] = None
    seller_name: Optional[str] = "Pranjay"
    parent_id: Optional[UUID] = None
