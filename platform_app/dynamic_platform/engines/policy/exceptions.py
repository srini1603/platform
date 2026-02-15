"""Policy engine exceptions. Authorization failures use AuthorizationError."""


class PolicyException(Exception):
    """Base exception for policy operations."""
    pass


class AuthorizationError(PolicyException):
    """Raised when policy evaluation denies access (single-record or explicit deny)."""
    def __init__(self, message: str = "Access denied"):
        self.message = message
        super().__init__(message)


class PolicyNotFound(PolicyException):
    """Raised when a policy is not found by id."""
    def __init__(self, policy_id: str):
        self.policy_id = policy_id
        super().__init__(f"Policy '{policy_id}' not found")
