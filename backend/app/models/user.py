"""
User Model
"""
import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlmodel import Field, Relationship, SQLModel
from app.core.time_utils import utcnow

if TYPE_CHECKING:
    from app.models.address import Address
    from app.models.cart import CartItem
    from app.models.order import Order
    from app.models.otp import OTPCode
    from app.models.wishlist import WishlistItem


class UserType(str, enum.Enum):
    """User type enum."""
    seller = "seller"
    customer = "customer"


class UserRole(str, enum.Enum):
    """User role enum."""
    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"


class SellerStatus(str, enum.Enum):
    """Seller application status."""
    none = "none"          # Not a seller / hasn't applied
    pending = "pending"    # Applied, awaiting admin approval
    approved = "approved"  # Approved — has seller email/password credentials
    rejected = "rejected"  # Rejected by admin


class UserBase(SQLModel):
    """User base fields."""
    email: str = Field(unique=True, index=True, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=20)
    full_name: Optional[str] = Field(default=None, max_length=255)
    business_name: Optional[str] = Field(default=None, max_length=255)
    # contact_email: optional email for notifications (separate from login email/phone-based email)
    # When users register via phone OTP, their login 'email' is auto-generated from the phone.
    # This field lets them provide a real email to receive approvals, order updates etc.
    contact_email: Optional[str] = Field(default=None, max_length=255)
    gst_number: Optional[str] = Field(default=None, max_length=15)
    pan: Optional[str] = Field(default=None, max_length=10)
    aadhaar: Optional[str] = Field(default=None, max_length=12)
    voter_id: Optional[str] = Field(default=None, max_length=20)
    shop_license: Optional[str] = Field(default=None, max_length=50)
    msme_number: Optional[str] = Field(default=None, max_length=50)
    udyog_aadhar: Optional[str] = Field(default=None, max_length=20)
    shop_establishment_license: Optional[str] = Field(default=None, max_length=50)
    kyc_document_type: Optional[str] = Field(default=None, max_length=50)
    kyc_document_url: Optional[str] = Field(default=None)
    kyc_verified_at: Optional[datetime] = Field(default=None)
    # Default to 'customer' — new phone-registered users are customers by default
    user_type: UserType = Field(default=UserType.customer)
    role: UserRole = Field(default=UserRole.CUSTOMER)
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)
    hashed_password: Optional[str] = Field(default=None)

    # Seller onboarding fields
    # seller_status is stored as plain VARCHAR in the DB (not a PG enum type)
    # Using sa_column to prevent SQLModel from trying to cast as 'sellerstatus' PG type
    seller_status: str = Field(
        default="none",
        sa_column=sa.Column(sa.String(20), default="none", nullable=False, server_default="none")
    )
    seller_invoice_url: Optional[str] = Field(default=None)      # Document uploaded at registration
    seller_bank_proof_url: Optional[str] = Field(default=None)   # Cancelled cheque/passbook/bank statement proof
    seller_username: Optional[str] = Field(default=None, max_length=255)  # Seller login email
    # Plain password stored temporarily for super-admin to read & share.
    seller_plain_password: Optional[str] = Field(default=None)
    bank_account_holder_name: Optional[str] = Field(default=None, max_length=255)
    bank_account_number: Optional[str] = Field(default=None, max_length=40)
    bank_ifsc: Optional[str] = Field(default=None, max_length=11)
    bank_name: Optional[str] = Field(default=None, max_length=255)


class User(UserBase, table=True):
    """User database model."""
    __tablename__ = "users"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    
    # Relationships
    addresses: list["Address"] = Relationship(back_populates="user")
    cart_items: list["CartItem"] = Relationship(back_populates="user")
    wishlist_items: list["WishlistItem"] = Relationship(back_populates="user")
    orders: list["Order"] = Relationship(back_populates="user")
    otp_codes: list["OTPCode"] = Relationship(back_populates="user")


class UserCreate(SQLModel):
    """Schema for creating user."""
    email: str
    phone: Optional[str] = None
    full_name: Optional[str] = None
    business_name: Optional[str] = None
    contact_email: Optional[str] = None
    gst_number: Optional[str] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None
    voter_id: Optional[str] = None
    shop_license: Optional[str] = None
    msme_number: Optional[str] = None
    udyog_aadhar: Optional[str] = None
    shop_establishment_license: Optional[str] = None
    user_type: UserType = UserType.customer
    bank_account_holder_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_ifsc: Optional[str] = None
    bank_name: Optional[str] = None


class UserUpdate(SQLModel):
    """Schema for updating user."""
    phone: Optional[str] = None
    full_name: Optional[str] = None
    business_name: Optional[str] = None
    contact_email: Optional[str] = None
    gst_number: Optional[str] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None
    voter_id: Optional[str] = None
    shop_license: Optional[str] = None
    msme_number: Optional[str] = None
    udyog_aadhar: Optional[str] = None
    shop_establishment_license: Optional[str] = None
    user_type: Optional[UserType] = None


class UserRead(UserBase):
    """Schema for reading user."""
    id: UUID
    created_at: datetime
    updated_at: datetime


class SellerCredentialsRead(SQLModel):
    """One-time response after seller approval — includes plain password."""
    id: UUID
    seller_username: str
    seller_plain_password: str
    seller_status: str   # "approved", "pending", "rejected", "none"
    business_name: Optional[str] = None
    full_name: Optional[str] = None
