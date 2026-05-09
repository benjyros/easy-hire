class NotFoundError(Exception):
    """Raised when a record with the requested ID does not exist."""


class ValidationError(Exception):
    """Raised when input data fails service-layer validation before persistence."""
