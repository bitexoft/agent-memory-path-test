"""Domain errors."""


class DomainError(Exception):
    """Base class for every rule this domain enforces."""


class UnknownKind(DomainError):
    """A fact of a kind the memory policy does not name."""


class SecretLikeValue(DomainError):
    """A value that looks like a card number: it is never kept."""


class MemoryFull(DomainError):
    """The memory holds only open-order lines, so there is nothing that can be dropped for room."""
