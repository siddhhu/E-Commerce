"""Home page bootstrap — one round-trip for initial shop load."""

import logging

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import response_cache
from app.database import get_session
from app.models.banner import BannerRead
from app.models.category import Category
from app.models.promo_code import PromoCodeRead
from app.services.banner_service import BannerService
from app.services.product_service import ProductService
from app.services.promo_code_service import PromoCodeService
from app.routers.categories import _category_product_image_map, _read_category
from sqlmodel import select

router = APIRouter()
logger = logging.getLogger(__name__)


class HomeBootstrapResponse(BaseModel):
    featured: list
    discounted: list
    categories: list
    promos: list
    banners: list


@router.get("/bootstrap", response_model=HomeBootstrapResponse)
async def home_bootstrap(
    featured_limit: int = Query(20, ge=1, le=50),
    discounted_limit: int = Query(20, ge=1, le=50),
    session: AsyncSession = Depends(get_session),
):
    """
    Single request for homepage: featured, discounts, categories, promos, banners.
    Replaces 5 separate frontend calls on first load.
    """
    cache_key = ("home_bootstrap", featured_limit, discounted_limit)
    cached = response_cache.get(cache_key)
    if cached is not None:
        return JSONResponse(
            content=cached,
            headers={"Cache-Control": "public, max-age=60, stale-while-revalidate=30"},
        )

    product_service = ProductService(session)
    promo_service = PromoCodeService(session)
    banner_service = BannerService(session)

    featured, _ = await product_service.list_product_summaries(
        limit=featured_limit, is_featured=True, is_active=True
    )
    discounted, _ = await product_service.list_product_summaries(
        limit=discounted_limit, is_active=True, is_discounted_featured=True
    )

    cat_result = await session.execute(
        select(Category)
        .where(Category.is_active == True)
        .order_by(Category.sort_order, Category.name)
    )
    category_rows = cat_result.scalars().all()
    fallback_images = await _category_product_image_map(session, category_rows)
    categories = [
        _read_category(c, fallback_images).model_dump(mode="json")
        for c in category_rows
    ]

    # Promos and banners are decoration: if either lookup breaks, the shop must
    # still open. Each is isolated (with a rollback, so the next query can run on
    # a clean transaction) instead of failing the whole bootstrap with a 500.
    try:
        promos = await promo_service.list_active_public(limit=3)
        promo_payload = [PromoCodeRead.model_validate(p).model_dump(mode="json") for p in promos]
    except Exception:
        logger.exception("home bootstrap: promo codes unavailable")
        await session.rollback()
        promo_payload = []

    try:
        banners = await banner_service.list_banners(is_active=True)
        banner_payload = [BannerRead.model_validate(b).model_dump(mode="json") for b in banners]
    except Exception:
        logger.exception("home bootstrap: banners unavailable")
        await session.rollback()
        banner_payload = []

    content = HomeBootstrapResponse(
        featured=[i.model_dump(mode="json") for i in featured],
        discounted=[i.model_dump(mode="json") for i in discounted],
        categories=categories,
        promos=promo_payload,
        banners=banner_payload,
    ).model_dump(mode="json")

    response_cache.set(cache_key, content, ttl_seconds=60)
    return JSONResponse(
        content=content,
        headers={"Cache-Control": "public, max-age=60, stale-while-revalidate=30"},
    )
