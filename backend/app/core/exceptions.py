"""Domain exceptions mapped to consistent HTTP error responses."""


class DomainError(Exception):
    """Base error for business rule and authorization failures."""

    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class NotFoundError(DomainError):
    """Raised when a requested entity does not exist for the active business."""

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(message, status_code=404, code="not_found")


class ConflictError(DomainError):
    """Raised on uniqueness or state-safeguard conflicts."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409, code="conflict")


class BusinessValidationError(DomainError):
    """Raised when business invariants (e.g. non-negative stock) would be violated."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=422, code="validation_error")


class UnauthorizedError(DomainError):
    """Raised when bearer authentication is missing or invalid."""

    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(message, status_code=401, code="unauthorized")


class ForbiddenError(DomainError):
    """Raised when an authenticated user lacks active business membership."""

    def __init__(self, message: str = "Access forbidden for this business.") -> None:
        super().__init__(message, status_code=403, code="forbidden")
