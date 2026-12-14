"""Helpers for normalizing numeric values from Persian-language data sources."""

from decimal import Decimal, InvalidOperation


_DIGIT_TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def normalize_numeric_text(value: str) -> str:
    """Convert Persian/Arabic digits and separators to a Decimal-compatible string."""
    normalized = value.translate(_DIGIT_TRANSLATION).strip()
    normalized = normalized.replace("٬", "").replace(",", "").replace(" ", "")
    normalized = normalized.replace("٫", ".")
    if not normalized:
        raise ValueError("numeric value is empty")
    return normalized


def parse_decimal(value: str | int | float | Decimal) -> Decimal:
    """Parse a numeric input without introducing binary-float arithmetic."""
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, float):
        result = Decimal(str(value))
    elif isinstance(value, int):
        result = Decimal(value)
    else:
        normalized = normalize_numeric_text(value)
        try:
            result = Decimal(normalized)
        except InvalidOperation as exc:
            raise ValueError(f"invalid numeric value: {value!r}") from exc
    if not result.is_finite():
        raise ValueError("numeric value must be finite")
    return result


def parse_integer(value: str | int) -> int:
    """Parse an integer quantity, rejecting fractional values."""
    number = parse_decimal(value)
    if number != number.to_integral_value():
        raise ValueError(f"expected an integer value, got {value!r}")
    return int(number)
