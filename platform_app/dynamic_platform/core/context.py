# core/context.py

from dataclasses import dataclass
from typing import Optional, List, Dict
import contextvars


_current_context: contextvars.ContextVar["Context"] = contextvars.ContextVar(
    "current_context"
)


@dataclass(frozen=True)
class Context:
    tenant_id: str
    user_id: str
    roles: List[str]
    request_id: Optional[str] = None
    source: Optional[str] = None
    schema_name: str = "test"
    attributes: Optional[Dict[str, str]] = None  # future-safe for policy attribute matching

    @staticmethod
    def set(
        *,
        tenant_id: str,
        user_id: str,
        roles: List[str],
        request_id: Optional[str] = None,
        source: Optional[str] = None,
        schema_name: str = "test",
        attributes: Optional[Dict[str, str]] = None,
    ):
        ctx = Context(
            tenant_id=tenant_id,
            user_id=user_id,
            roles=roles,
            request_id=request_id,
            source=source,
            schema_name=schema_name,
            attributes=attributes,
        )
        return _current_context.set(ctx)

    @staticmethod
    def current() -> "Context":
        try:
            return _current_context.get()
        except LookupError:
            raise RuntimeError("Context is not set")

    @staticmethod
    def reset(token) -> None:
        _current_context.reset(token)
    
    def is_system(self) -> bool:
        return self.source == "system"

    def has_role(self, role: str) -> bool:
        return role in self.roles


