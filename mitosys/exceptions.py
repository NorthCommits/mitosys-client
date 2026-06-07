from __future__ import annotations


class MitosysError(Exception):
    """Base class for all Mitosys SDK errors."""


class MitosysNetworkError(MitosysError):
    """Raised when the backend cannot be reached."""


class MitosysBackendError(MitosysError):
    """Raised when the backend returns an error response."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
