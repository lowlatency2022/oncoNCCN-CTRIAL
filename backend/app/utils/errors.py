"""Shared exception types, mapped to HTTP responses in app/main.py."""


class ProfileValidationError(Exception):
    """Raised when clinician-mode required fields (REQ-F-3) are missing."""

    def __init__(self, missing_fields: list[str]):
        self.missing_fields = missing_fields
        super().__init__(f"Missing required clinician-mode fields: {', '.join(missing_fields)}")
