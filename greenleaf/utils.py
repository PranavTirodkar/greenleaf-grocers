"""Utility helpers: validation, formatting and small pure functions."""
from __future__ import annotations

from datetime import date, datetime, timedelta

DATE_FMT = "%Y-%m-%d"
TIME_FMT = "%H:%M:%S"


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def parse_date(value: str) -> date:
    """Parse an ISO ``YYYY-MM-DD`` string, raising ValidationError on failure."""
    if not value:
        raise ValidationError("Date is required.")
    try:
        return datetime.strptime(value.strip(), DATE_FMT).date()
    except (ValueError, AttributeError):
        raise ValidationError(f"Invalid date '{value}'. Expected YYYY-MM-DD.")


def is_valid_date(value: str) -> bool:
    try:
        parse_date(value)
        return True
    except ValidationError:
        return False


def require_non_negative_int(value, field: str) -> int:
    """Coerce *value* to int and reject negatives / non-integers."""
    try:
        ivalue = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a whole number.")
    if ivalue < 0:
        raise ValidationError(f"{field} cannot be negative.")
    return ivalue


def require_positive_int(value, field: str) -> int:
    ivalue = require_non_negative_int(value, field)
    if ivalue <= 0:
        raise ValidationError(f"{field} must be greater than zero.")
    return ivalue


def require_non_negative_float(value, field: str) -> float:
    try:
        fvalue = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a number.")
    if fvalue < 0:
        raise ValidationError(f"{field} cannot be negative.")
    return round(fvalue, 2)


def require_positive_float(value, field: str) -> float:
    fvalue = require_non_negative_float(value, field)
    if fvalue <= 0:
        raise ValidationError(f"{field} must be greater than zero.")
    return fvalue


def require_text(value, field: str, max_len: int = 120) -> str:
    if value is None or not str(value).strip():
        raise ValidationError(f"{field} is required.")
    text = str(value).strip()
    if len(text) > max_len:
        raise ValidationError(f"{field} must be at most {max_len} characters.")
    return text


def days_until(date_str: str, reference: date | None = None) -> int | None:
    """Whole days from *reference* (default today) until *date_str*."""
    if not date_str:
        return None
    try:
        target = parse_date(date_str)
    except ValidationError:
        return None
    ref = reference or date.today()
    return (target - ref).days


def format_currency(amount: float) -> str:
    return f"${amount:,.2f}"


def now_parts() -> tuple[str, str]:
    """Return (date_str, time_str) for the current local moment."""
    now = datetime.now()
    return now.strftime(DATE_FMT), now.strftime(TIME_FMT)


def next_week_dates(reference: date | None = None, days: int = 7) -> list[date]:
    ref = reference or date.today()
    return [ref + timedelta(days=i) for i in range(1, days + 1)]