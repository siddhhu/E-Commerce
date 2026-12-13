"""
Order Model
"""
import enum
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlmodel import Column, Field, JSON, Relationship, SQLModel
from app.core.time_utils import utcnow

if TYPE_CHECKING:
    from app.models.address import Address
    from app.models.product import Product
    from app.models.user import User


class OrderStatus(str, enum.Enum):
    """Order status enum."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class PaymentStatus(str, enum.Enum):
    """Payment status enum."""
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentMethod(str, enum.Enum):
    """Payment method enum."""
    COD = "cod"
    ONLINE = "online"


class OrderBase(SQLModel):
    """Order base fields."""
    order_number: str = Field(unique=True, index=True, max_length=50)
    status: OrderStatus = Field(default=OrderStatus.PENDING)
    payment_status: PaymentStatus = Field(default=PaymentStatus.PENDING)
    payment_method: Optional[PaymentMethod] = Field(default=None)
    subtotal: Decimal = Field(max_digits=12, decimal_places=2)
    promo_code: Optional[str] = Field(default=None, max_length=50)
    discount_amount: Decimal = Field(default=Decimal("0"), max_digits=12, decimal_places=2)
    shipping_amount: Decimal = Field(default=Decimal("0"), max_digits=12, decimal_places=2)
    tax_amount: Decimal = Field(default=Decimal("0"), max_digits=12, decimal_places=2)
    total_amount: Decimal = Field(max_digits=12, decimal_places=2)
    notes: Optional[str] = Field(default=None)

    # Seller invoice upload (stored in Supabase)
    invoice_url: Optional[str] = Field(default=None, max_length=500)
    
    # Razorpay specific fields
    razorpay_order_id: Optional[str] = Field(default=None, max_length=100)
    razorpay_payment_id: Optional[str] = Field(default=None, max_length=100)
    razorpay_signature: Optional[str] = Field(default=None)


class Order(OrderBase, table=True):
    """Order database model."""
    __tablename__ = "orders"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: Optional[UUID] = Field(default=None, foreign_key="users.id", index=True)
    shipping_address_id: Optional[UUID] = Field(default=None, foreign_key="addresses.id")
    shipping_address_data: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    order_metadata: dict = Field(default_factory=dict, sa_column=Column(JSON))
    placed_at: Optional[datetime] = Field(default=None)
    shipped_at: Optional[datetime] = Field(default=None)
    delivered_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    
    # Relationships
    user: Optional["User"] = Relationship(back_populates="orders")
    items: list["OrderItem"] = Relationship(back_populates="order")
    shipping_address: Optional["Address"] = Relationship()


class OrderItemBase(SQLModel):
    """Order item base fields."""
    product_name: str = Field(max_length=255)
    product_sku: str = Field(max_length=100)
    unit_price: Decimal = Field(max_digits=10, decimal_places=2)
    quantity: int
    total_price: Decimal = Field(max_digits=12, decimal_places=2)
    is_cancelled: bool = Field(default=False)
    cancelled_at: Optional[datetime] = Field(default=None)
    cancellation_reason: Optional[str] = Field(default=None, max_length=500)


class OrderItem(OrderItemBase, table=True):
    """Order item database model."""
    __tablename__ = "order_items"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    order_id: UUID = Field(foreign_key="orders.id")
    product_id: Optional[UUID] = Field(default=None, foreign_key="products.id")
    created_at: datetime = Field(default_factory=utcnow)
    
    # Relationships
    order: "Order" = Relationship(back_populates="items")


class OrderItemCreate(SQLModel):
    """Schema for creating order item."""
    product_id: UUID
    quantity: int


class OrderItemRead(OrderItemBase):
    """Schema for reading order item."""
    id: UUID
    order_id: UUID
    product_id: Optional[UUID]


class OrderCreate(SQLModel):
    """Schema for creating order."""
    shipping_address_id: UUID
    payment_method: PaymentMethod
    notes: Optional[str] = None
    items: list[OrderItemCreate]


class OrderUpdate(SQLModel):
    """Schema for updating order."""
    status: Optional[OrderStatus] = None
    payment_status: Optional[PaymentStatus] = None
    notes: Optional[str] = None


class OrderRead(OrderBase):
    """Schema for reading order."""
    id: UUID
    user_id: Optional[UUID]
    shipping_address_id: Optional[UUID]
    placed_at: Optional[datetime]
    shipped_at: Optional[datetime]
    delivered_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead] = []
    order_metadata: dict = Field(default_factory=dict)
    
    # Extra fields for admin display
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    shipping_address_data: Optional[dict] = None


class OrderListRead(SQLModel):
    """Schema for order listing (lighter)."""
    id: UUID
    order_number: str
    status: OrderStatus
    payment_status: PaymentStatus
    payment_method: Optional[PaymentMethod] = None
    total_amount: Decimal
    items_count: int
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    product_summary: Optional[str] = None
    placed_at: Optional[datetime]
    created_at: datetime


def build_order_read(order: Order) -> OrderRead:
    """Build the API response with stable customer and address details."""
    order_read = OrderRead.model_validate(order)
    if order.user:
        order_read.customer_name = order.user.full_name
        order_read.customer_email = order.user.email
        order_read.customer_phone = order.user.phone
    if order.shipping_address_data:
        order_read.shipping_address_data = order.shipping_address_data
    elif order.shipping_address:
        order_read.shipping_address_data = order.shipping_address.model_dump()
    return order_read
