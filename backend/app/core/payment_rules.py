"""Payment eligibility rules — COD allowed only in Darbhanga PIN codes."""

# All Darbhanga district PIN codes start with 8460 (846001–846009 and more).
COD_ALLOWED_PIN_PREFIX = "8460"

COD_RESTRICTED_MESSAGE = (
    "Cash on delivery is available only in Darbhanga. "
    "Please use online payment for other delivery areas."
)


def normalize_pin_code(postal_code: str) -> str:
    """Extract the first 6 digits from a postal code string."""
    digits = "".join(ch for ch in postal_code if ch.isdigit())
    return digits[:6]


def is_cod_allowed(postal_code: str, state: str = "") -> bool:
    """Return True when COD is available for the delivery PIN code."""
    _ = state  # kept for call-site compatibility
    pin = normalize_pin_code(postal_code)
    return len(pin) == 6 and pin.startswith(COD_ALLOWED_PIN_PREFIX)


def is_cod_allowed_for_state(state: str) -> bool:
    """Deprecated: use is_cod_allowed with postal_code. Always False without PIN."""
    _ = state
    return False
