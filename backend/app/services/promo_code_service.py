"""Promo Code Service"""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.cache import response_cache
from app.core.exceptions import BadRequestException, NotFoundException
from app.models.promo_code import PromoCode, PromoCodeCreate, PromoCodeUpdate, PromoDiscountType

MIN_PAYABLE_AFTER_PROMO = Decimal("1.00")


def _utcnow() -> datetime:
    """Timezone-aware UTC now.

    `promo_codes.expires_at`/`updated_at` are TIMESTAMP WITH TIME ZONE in Postgres,
    and asyncpg rejects naive datetimes bound against those columns
    ("Datetime values must have timezone information").
    """
    return datetime.now(timezone.utc)


def _aware(value: datetime | None) -> datetime | None:
    """Treat incoming naive datetimes as UTC so they can be written to a tz column."""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=timezone.utc)


class PromoCodeService:
    """Service for promo code operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def normalize_code(code: str) -> str:
        return (code or "").strip().upper()

    async def list_promo_codes(self, skip: int = 0, limit: int = 50) -> list[PromoCode]:
        result = await self.session.execute(
            select(PromoCode).order_by(PromoCode.created_at.desc()).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def list_active_public(self, limit: int = 6) -> list[PromoCode]:
        now = _utcnow()
        result = await self.session.execute(
            select(PromoCode)
            .where(
                PromoCode.is_active == True,  # noqa: E712
                PromoCode.discount_value > 0,
                or_(PromoCode.expires_at == None, PromoCode.expires_at >= now),  # noqa: E711
                or_(PromoCode.max_uses == None, PromoCode.used_count < PromoCode.max_uses),  # noqa: E711
            )
            .order_by(PromoCode.updated_at.desc())
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_code(self, code: str) -> PromoCode:
        normalized = self.normalize_code(code)
        result = await self.session.execute(select(PromoCode).where(PromoCode.code == normalized))
        promo = result.scalar_one_or_none()
        if not promo:
            raise NotFoundException("Promo code")
        return promo

    def compute_discount(self, promo: PromoCode, subtotal: Decimal) -> Decimal:
        """Compute discount amount for a subtotal (GST-inclusive subtotal)."""
        if subtotal <= 0:
            return Decimal("0")

        if promo.discount_type == PromoDiscountType.flat:
            discount = promo.discount_value
        else:
            discount = (subtotal * promo.discount_value) / Decimal("100")
            if promo.max_discount_amount is not None:
                discount = min(discount, promo.max_discount_amount)

        # Never exceed subtotal
        if discount < 0:
            discount = Decimal("0")
        if discount > subtotal:
            discount = subtotal
        return discount

    def compute_valid_discount(self, promo: PromoCode, subtotal: Decimal) -> Decimal:
        """Compute discount and reject coupons that make product value zero."""
        discount = self.compute_discount(promo, subtotal)
        payable_amount = subtotal - discount

        if discount <= 0:
            raise BadRequestException("Invalid promo code")

        if payable_amount < MIN_PAYABLE_AFTER_PROMO:
            raise BadRequestException(
                "Add more quantity or products to use this promo code. "
                "Promo discount cannot make the order value zero."
            )

        return discount

    async def create(self, data: PromoCodeCreate) -> PromoCode:
        normalized = self.normalize_code(data.code)
        # Uniqueness is also enforced in DB
        existing = await self.session.execute(select(PromoCode).where(PromoCode.code == normalized))
        if existing.scalar_one_or_none():
            raise BadRequestException("Promo code already exists")

        promo = PromoCode(
            code=normalized,
            discount_type=data.discount_type,
            discount_value=data.discount_value,
            max_discount_amount=data.max_discount_amount,
            is_active=data.is_active,
            max_uses=data.max_uses,
            expires_at=_aware(data.expires_at),
        )
        self.session.add(promo)
        await self.session.commit()
        await self.session.refresh(promo)
        response_cache.clear_prefix("promo_codes_active")
        return promo

    async def update(self, promo: PromoCode, data: PromoCodeUpdate) -> PromoCode:
        update_data = data.model_dump(exclude_unset=True)
        if "expires_at" in update_data:
            update_data["expires_at"] = _aware(update_data["expires_at"])
        for field, value in update_data.items():
            setattr(promo, field, value)
        promo.updated_at = _utcnow()
        self.session.add(promo)
        await self.session.commit()
        await self.session.refresh(promo)
        response_cache.clear_prefix("promo_codes_active")
        return promo

    async def validate_for_subtotal(self, code: str, subtotal: Decimal) -> PromoCode:
        promo = await self.get_by_code(code)

        if not promo.is_active:
            raise BadRequestException("Promo code is inactive")

        if promo.expires_at and promo.expires_at < _utcnow():
            raise BadRequestException("Promo code has expired")

        if promo.max_uses is not None and promo.used_count >= promo.max_uses:
            raise BadRequestException("Promo code usage limit reached")

        if promo.discount_value <= 0:
            raise BadRequestException("Invalid promo code")

        if promo.discount_type == PromoDiscountType.percent:
            if promo.discount_value > 100:
                raise BadRequestException("Invalid promo code")
            if promo.max_discount_amount is not None and promo.max_discount_amount < 0:
                raise BadRequestException("Invalid promo code")

        if subtotal <= 0:
            raise BadRequestException("Cart subtotal is invalid")

        return promo

    async def mark_used(self, promo: PromoCode) -> None:
        promo.used_count += 1
        promo.updated_at = _utcnow()
        self.session.add(promo)
        await self.session.commit()
        response_cache.clear_prefix("promo_codes_active")
