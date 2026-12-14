"""
Admin Email Router - Shows whether order emails can be sent.

Admin only. Reports the real Resend settings that the running server loaded,
and can send one test email to prove delivery works.
"""
from fastapi import APIRouter, Depends, Query

from app.config import settings
from app.core.dependencies import get_current_admin
from app.models.user import User
from app.services.email_service import email_service

router = APIRouter()


@router.get("/status")
async def email_status(
    send_test: bool = Query(False, description="Send a test email to the admin address"),
    current_user: User = Depends(get_current_admin),
):
    """Check Resend configuration and optionally send one real test email."""
    key = settings.resend_api_key or ""
    result = {
        "configured": bool(key),
        # Never return the full key. Last 4 characters are enough to compare
        # with the key shown in the Resend dashboard.
        "key_tail": key[-4:] if key else None,
        "key_length": len(key),
        "from_email": settings.email_from,
        "admin_email": settings.admin_email,
        "frontend_url": settings.frontend_url,
        "service_enabled": email_service._enabled,
        "test_sent": None,
    }

    if send_test:
        if not key:
            result["test_sent"] = False
            result["test_error"] = "RESEND_API_KEY is not set on this server"
        else:
            ok = await email_service.send_order_notification_to_admin(
                order_number="TEST-ORDER-0001",
                customer_contact="test@example.com",
                customer_name="Email test",
                total_amount=1.0,
                items_count=1,
            )
            result["test_sent"] = ok

    return result
