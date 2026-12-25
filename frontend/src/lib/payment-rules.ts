// All Darbhanga district PIN codes start with 8460.
export const COD_ALLOWED_PIN_PREFIX = '8460';

export const COD_RESTRICTED_MESSAGE =
    'Cash on delivery is available only in Darbhanga. Please use online payment for other delivery areas.';

export function normalizePinCode(postalCode: string): string {
    return postalCode.replace(/\D/g, '').slice(0, 6);
}

export function isCodAllowedForPostalCode(postalCode: string): boolean {
    const pin = normalizePinCode(postalCode);
    return pin.length === 6 && pin.startsWith(COD_ALLOWED_PIN_PREFIX);
}

/** @deprecated Use isCodAllowedForPostalCode */
export function isCodAllowedForState(_state: string): boolean {
    return false;
}
