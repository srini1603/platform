"""
PolicyRepository: loads policy rules for evaluation and persists admin CRUD.
No tenant_id; tenant isolation is by schema.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

import uuid
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import Session, joinedload

from .schema import Policy, PolicySubject, PolicyCondition, PolicyFieldPermission
from .exceptions import PolicyNotFound


class PolicyRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_candidate_policies(
        self,
        action: str,
        resource: str,
        module_id: Optional[str],
    ) -> List[Policy]:
        """Load policies that match action, resource, and module (NULL or match)."""
        conditions = [
            Policy.is_active == True,
            Policy.action == action,
            Policy.resource == resource,
        ]
        if module_id is not None:
            conditions.append(or_(Policy.module_id.is_(None), Policy.module_id == module_id))
        else:
            conditions.append(Policy.module_id.is_(None))

        stmt = (
            select(Policy)
            .where(and_(*conditions))
            .options(
                joinedload(Policy.subjects),
                joinedload(Policy.conditions),
                joinedload(Policy.field_permissions),
            )
            .order_by(Policy.priority.desc())
        )
        return list(self.session.execute(stmt).unique().scalars().all())

    def get_policy_by_id(self, policy_id: str) -> Optional[Policy]:
        stmt = (
            select(Policy)
            .where(Policy.id == policy_id)
            .options(
                joinedload(Policy.subjects),
                joinedload(Policy.conditions),
                joinedload(Policy.field_permissions),
            )
        )
        return self.session.execute(stmt).unique().scalar_one_or_none()

    def list_policies(self, module_id: Optional[str]) -> List[Policy]:
        conditions = []
        if module_id is not None:
            conditions.append(or_(Policy.module_id.is_(None), Policy.module_id == module_id))
        stmt = (
            select(Policy)
            .options(
                joinedload(Policy.subjects),
                joinedload(Policy.conditions),
                joinedload(Policy.field_permissions),
            )
            .order_by(Policy.priority.desc())
        )
        if conditions:
            stmt = stmt.where(and_(*conditions))
        return list(self.session.execute(stmt).unique().scalars().all())

    def insert_policy(
        self,
        policy_id: str,
        name: str,
        description: Optional[str],
        module_id: Optional[str],
        effect: str,
        action: str,
        resource: str,
        priority: int,
        is_active: bool,
        subjects: List[Dict[str, Any]],
        conditions: List[Dict[str, Any]],
        field_permissions: List[Dict[str, Any]],
    ) -> Policy:
        now = datetime.utcnow()
        policy = Policy(
            id=policy_id,
            module_id=module_id,
            name=name,
            description=description,
            effect=effect,
            action=action,
            resource=resource,
            priority=priority,
            is_active=is_active,
            created_at=now,
            updated_at=now,
        )
        self.session.add(policy)
        for s in subjects:
            sub = PolicySubject(
                id=str(uuid.uuid4()),
                policy_id=policy_id,
                subject_type=s["subject_type"],
                subject_key=s["subject_key"],
                subject_value=s.get("subject_value"),
            )
            self.session.add(sub)
        for c in conditions:
            cond = PolicyCondition(
                id=str(uuid.uuid4()),
                policy_id=policy_id,
                lhs=c["lhs"],
                operator=c["operator"],
                rhs_type=c["rhs_type"],
                rhs_value=c.get("rhs_value"),
            )
            self.session.add(cond)
        for f in field_permissions:
            fp = PolicyFieldPermission(
                id=str(uuid.uuid4()),
                policy_id=policy_id,
                field_name=f["field_name"],
                permission=f["permission"],
            )
            self.session.add(fp)
        self.session.commit()
        self.session.refresh(policy)
        return policy

    def update_policy(self, policy_id: str, policy_data: Dict[str, Any]) -> None:
        policy = self.get_policy_by_id(policy_id)
        if not policy:
            raise PolicyNotFound(policy_id)
        policy.name = policy_data.get("name", policy.name)
        policy.description = policy_data.get("description", policy.description)
        policy.module_id = policy_data.get("module_id", policy.module_id)
        policy.effect = policy_data.get("effect", policy.effect)
        policy.action = policy_data.get("action", policy.action)
        policy.resource = policy_data.get("resource", policy.resource)
        policy.priority = policy_data.get("priority", policy.priority)
        policy.is_active = policy_data.get("is_active", policy.is_active)
        policy.updated_at = datetime.utcnow()
        if "subjects" in policy_data:
            for s in policy.subjects:
                self.session.delete(s)
            for s in policy_data["subjects"]:
                sub = PolicySubject(
                    id=str(uuid.uuid4()),
                    policy_id=policy_id,
                    subject_type=s["subject_type"],
                    subject_key=s["subject_key"],
                    subject_value=s.get("subject_value"),
                )
                self.session.add(sub)
        if "conditions" in policy_data:
            for c in policy.conditions:
                self.session.delete(c)
            for c in policy_data["conditions"]:
                cond = PolicyCondition(
                    id=str(uuid.uuid4()),
                    policy_id=policy_id,
                    lhs=c["lhs"],
                    operator=c["operator"],
                    rhs_type=c["rhs_type"],
                    rhs_value=c.get("rhs_value"),
                )
                self.session.add(cond)
        if "field_permissions" in policy_data:
            for fp in policy.field_permissions:
                self.session.delete(fp)
            for f in policy_data["field_permissions"]:
                fp = PolicyFieldPermission(
                    id=str(uuid.uuid4()),
                    policy_id=policy_id,
                    field_name=f["field_name"],
                    permission=f["permission"],
                )
                self.session.add(fp)
        self.session.commit()

    def delete_policy(self, policy_id: str) -> None:
        policy = self.get_policy_by_id(policy_id)
        if not policy:
            raise PolicyNotFound(policy_id)
        self.session.delete(policy)
        self.session.commit()
