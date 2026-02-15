"""
PolicyService: runtime evaluation (evaluate).
PolicyAdminService: policy CRUD (create_policy, update_policy, delete_policy, list_policies).
DB-backed, no tenant_id; constructor injection only.
"""
from typing import Any, Dict, List, Optional, Set

from sqlalchemy.orm import Session
from sqlalchemy import or_

from dynamic_platform.core.context import Context
from dynamic_platform.core.types import PolicyIntent, PolicyDecision, PolicyAction
from dynamic_platform.core.interfaces.policy import PolicyService as PolicyServiceInterface
from dynamic_platform.core.interfaces.policy import PolicyAdminService as PolicyAdminServiceInterface

from .repository import PolicyRepository
from .compiler import build_policy_filter
from .schema import Policy


def _subject_matches(policy: Policy, context: Context) -> bool:
    """True if at least one subject of the policy matches the context."""
    for sub in policy.subjects:
        if sub.subject_type == "role" and sub.subject_key in context.roles:
            return True
        if sub.subject_type == "user" and sub.subject_key == context.user_id:
            return True
        if sub.subject_type == "attribute" and getattr(context, "attributes", None):
            key = sub.subject_key
            val = context.attributes.get(key)
            if sub.subject_value is None or sub.subject_value == val:
                return True
    return False


def _collect_field_permissions(
    policies: List[Policy],
    intent_action: str,
) -> tuple[Set[str], Set[str]]:
    """
    denied_fields = union of all deny rules (permission 'deny' or write-denied for read).
    allowed_fields = union of allow rules minus denied_fields.
    For read: permission 'read' or 'write' -> allow; 'deny' -> deny.
    For write: permission 'write' -> allow; 'read' or 'deny' -> deny.
    """
    allowed: Set[str] = set()
    denied: Set[str] = set()
    for p in policies:
        for fp in p.field_permissions:
            if fp.permission == "deny":
                denied.add(fp.field_name)
            elif intent_action == "read":
                if fp.permission in ("read", "write"):
                    allowed.add(fp.field_name)
            else:
                if fp.permission == "write":
                    allowed.add(fp.field_name)
    allowed = allowed - denied
    return allowed, denied


class PolicyEngine(PolicyServiceInterface, PolicyAdminServiceInterface):
    """
    Single provider: DB-backed policy evaluation and admin.
    record_table: optional SQLAlchemy Record model for building record_filter (resource=record).
    """

    def __init__(
        self,
        session: Session,
        repository: PolicyRepository,
        record_table: Optional[Any] = None,
    ):
        self.session = session
        self.repository = repository
        self._record_table = record_table

    def evaluate(self, intent: PolicyIntent) -> PolicyDecision:
        context = Context.current()
        action_str = intent.action.value if isinstance(intent.action, PolicyAction) else intent.action
        resource_str = intent.resource.name
        module_id = getattr(intent, "module_id", None)

        candidates = self.repository.get_candidate_policies(action_str, resource_str, module_id)
        matching = [p for p in candidates if _subject_matches(p, context)]

        if not matching:
            return PolicyDecision(allow=False, record_filter=None, allowed_fields=None, denied_fields=None)

        # Sort by priority DESC (repository already does this)
        # DENY overrides: first DENY -> immediate deny
        denials = [p for p in matching if p.effect == "deny"]
        if denials:
            denied_allowed, denied_denied = _collect_field_permissions(denials, action_str)
            return PolicyDecision(
                allow=False,
                record_filter=None,
                allowed_fields=None,
                denied_fields=denied_denied or None,
            )

        allows = [p for p in matching if p.effect == "allow"]
        if not allows:
            return PolicyDecision(allow=False, record_filter=None, allowed_fields=None, denied_fields=None)

        # Combine ALLOW policy filters with OR (only for record resource and when we have record_table)
        record_filter = None
        if resource_str == "record" and self._record_table and allows:
            parts = []
            for p in allows:
                if p.conditions:
                    expr = build_policy_filter(self._record_table, p.conditions, context)
                    if expr is not None:
                        parts.append(expr)
            if parts:
                record_filter = or_(*parts)

        allowed_fields, denied_fields = _collect_field_permissions(allows, action_str)
        return PolicyDecision(
            allow=True,
            record_filter=record_filter,
            allowed_fields=allowed_fields or None,
            denied_fields=denied_fields or None,
        )

    # --- PolicyAdminService ---

    def create_policy(self, policy_data: dict) -> str:
        import uuid
        policy_id = str(uuid.uuid4())
        self.repository.insert_policy(
            policy_id=policy_id,
            name=policy_data["name"],
            description=policy_data.get("description"),
            module_id=policy_data.get("module_id"),
            effect=policy_data["effect"],
            action=policy_data["action"],
            resource=policy_data["resource"],
            priority=policy_data.get("priority", 0),
            is_active=policy_data.get("is_active", True),
            subjects=policy_data.get("subjects", []),
            conditions=policy_data.get("conditions", []),
            field_permissions=policy_data.get("field_permissions", []),
        )
        return policy_id

    def update_policy(self, policy_id: str, policy_data: dict) -> None:
        self.repository.update_policy(policy_id, policy_data)

    def delete_policy(self, policy_id: str) -> None:
        self.repository.delete_policy(policy_id)

    def list_policies(self, module_id: str) -> List[dict]:
        # Empty string means "list all"
        policies = self.repository.list_policies(module_id if module_id else None)
        return [_policy_to_dict(p) for p in policies]


def _policy_to_dict(p: Policy) -> dict:
    return {
        "id": p.id,
        "module_id": p.module_id,
        "name": p.name,
        "description": p.description,
        "effect": p.effect,
        "action": p.action,
        "resource": p.resource,
        "priority": p.priority,
        "is_active": p.is_active,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        "subjects": [
            {"subject_type": s.subject_type, "subject_key": s.subject_key, "subject_value": s.subject_value}
            for s in p.subjects
        ],
        "conditions": [
            {"lhs": c.lhs, "operator": c.operator, "rhs_type": c.rhs_type, "rhs_value": c.rhs_value}
            for c in p.conditions
        ],
        "field_permissions": [
            {"field_name": f.field_name, "permission": f.permission}
            for f in p.field_permissions
        ],
    }
