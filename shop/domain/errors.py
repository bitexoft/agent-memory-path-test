"""Domain errors."""


class DomainError(Exception):
    """Base class for every rule this domain enforces."""


class UnknownKind(DomainError):
    """A fact of a kind the memory policy does not name."""


class SecretLikeValue(DomainError):
    """A value that looks like a card number: it is never kept."""


class MemoryFull(DomainError):
    """The memory holds only open-order lines, so there is nothing that can be dropped for room."""


class RateLimited(DomainError):
    """The model asks to go slower; `retry_after` is the seconds it asked for, or None."""

    def __init__(self, message: str = "", retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class ModelTimeout(DomainError):
    """The model did not answer in time."""


class ModelUnavailable(DomainError):
    """The model could not be reached or refused the call."""
