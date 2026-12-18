"""Exception hierarchy. Every business-rule failure raises a ParkSmartError subclass."""


class ParkSmartError(Exception):
    """Base class for all errors raised on purpose by the system."""


class ValidationError(ParkSmartError):
    """The input is missing or has the wrong form."""


class NotFoundError(ParkSmartError):
    """A requested record does not exist."""


class PermissionDenied(ParkSmartError):
    """The current user may not perform this action."""


class BusinessRuleError(ParkSmartError):
    """The request is well formed but breaks a business rule (BR1 to BR6)."""


class InvalidTransition(BusinessRuleError):
    """A status change that the state diagram does not allow."""


class NoSpaceAvailable(BusinessRuleError):
    """No free parking space of the needed type."""


class PaymentFailed(BusinessRuleError):
    """The payment gateway declined the payment."""
