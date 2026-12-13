"""
Admin Storage Router - Shows whether file storage (Supabase) works.
Admin only. Uploads a tiny test file and returns the real error if it fails.
"""
from fastapi import APIRouter, Depends

from app.config import settings
from app.core.dependencies import get_current_admin
from app.models.user import User
from app.services.storage_service import storage_service

router = APIRouter()

# Smallest valid 1x1 PNG.
PROBE_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d494844520000000100000001080600000"
    "01f15c4890000000a49444154789c6360000002000154a24f6d0000000049454e44ae426082"
)


@router.get("/status")
async def storage_status(current_user: User = Depends(get_current_admin)):
    """Check Supabase storage configuration and do a real test upload."""
    configured = bool(settings.supabase_url and settings.supabase_key)
    upload_url = await storage_service.upload_file(
        PROBE_PNG, "storage-check.png", content_type="image/png", folder="banners"
    )

    if upload_url and upload_url.startswith("/uploads/"):
        mode = "local_disk"
    elif upload_url:
        mode = "supabase"
    else:
        mode = "none"

    return {
        "configured": configured,
        "supabase_host": (settings.supabase_url or "").split("//")[-1].split("/")[0] or None,
        "key_present": bool(settings.supabase_key),
        "bucket": settings.supabase_bucket,
        "upload_ok": bool(upload_url),
        "mode": mode,
        "url": upload_url,
        "last_error": storage_service.last_error,
    }
