# core/types.py
from dataclasses import dataclass
from typing import Dict, Any, List
from datetime import datetime
from enum import Enum
from typing import Optional

@dataclass(frozen=True)
class Record:
    id: str
    module: str
    data: Dict[str, Any]

    created_at: datetime
    updated_at: datetime

    created_by: str
    updated_by: str

@dataclass(frozen=True)
class RecordPage:
    items: List[Record]
    total: int
    page: int
    page_size: int


@dataclass(frozen=True)
class PolicyAction(str, Enum):
    READ = "read"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"

@dataclass(frozen=True)
class PolicyResource:
    """
    Represents a protected resource in the platform.
    """
    name: str  # e.g. "record", "field", "attachment", "storage"

@dataclass(frozen=True)
class CoreResources:
    RECORD = PolicyResource("record")
    FIELD = PolicyResource("field")
    MODULE = PolicyResource("module")
    ATTACHMENT = PolicyResource("attachment")


@dataclass(frozen=True)
class PolicyIntent:
    action: PolicyAction
    resource: PolicyResource
    module_id: Optional[str] = None

    # Narrowing (resource-specific)
    record_id: Optional[str] = None
    field_name: Optional[str] = None
    resource_id: Optional[str] = None

@dataclass(frozen=True)
class PolicyDecision:
    """
    Result of policy evaluation.

    - allow=False  -> hard deny
    - record_filter -> injected into DB query (before execution)
    - allowed_fields / denied_fields -> projection & write masking
    """
    allow: bool

    # Query-level constraint (SQLAlchemy expression or subquery)
    record_filter: Optional[Any] = None

    # Field-level controls
    allowed_fields: Optional[Set[str]] = None
    denied_fields: Optional[Set[str]] = None






