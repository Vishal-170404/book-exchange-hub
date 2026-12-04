import re

from django.core.exceptions import ValidationError


def normalize_isbn(value):
    """Strip spaces/hyphens and upper-case a trailing X."""
    return re.sub(r"[\s-]", "", str(value)).upper()


def validate_isbn(value):
    """Accept a valid ISBN-10 or ISBN-13 (format AND check digit)."""
    isbn = normalize_isbn(value)

    if re.fullmatch(r"\d{9}[\dX]", isbn):  # ISBN-10
        total = sum((10 - i) * (10 if ch == "X" else int(ch)) for i, ch in enumerate(isbn))
        if total % 11 == 0:
            return
    elif re.fullmatch(r"\d{13}", isbn):  # ISBN-13
        total = sum(int(ch) * (1 if i % 2 == 0 else 3) for i, ch in enumerate(isbn))
        if total % 10 == 0:
            return

    raise ValidationError(
        "Enter a valid ISBN-10 or ISBN-13 (digits with optional hyphens, correct check digit).",
        code="invalid_isbn",
    )
