import os

from django.core.exceptions import ValidationError

ALLOWED_AVATAR_EXTENSIONS = ["jpg", "jpeg", "png", "gif"]
MAX_AVATAR_SIZE_MB = 2


def validate_avatar(file):
    """Reject avatars with a wrong extension or larger than 2 MB."""
    # Files already stored on disk were validated when they were uploaded.
    if getattr(file, "_committed", False):
        return

    extension = os.path.splitext(file.name)[1].lower().lstrip(".")
    if extension not in ALLOWED_AVATAR_EXTENSIONS:
        raise ValidationError(
            "Unsupported file type '.%(ext)s'. Allowed: %(allowed)s.",
            code="invalid_extension",
            params={"ext": extension, "allowed": ", ".join(ALLOWED_AVATAR_EXTENSIONS)},
        )

    if file.size > MAX_AVATAR_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            "Image is too large (%(size).1f MB). Maximum size is %(max)d MB.",
            code="file_too_large",
            params={"size": file.size / (1024 * 1024), "max": MAX_AVATAR_SIZE_MB},
        )
