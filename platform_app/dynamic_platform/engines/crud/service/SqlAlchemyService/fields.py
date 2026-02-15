from typing import List, Dict, Any
from sqlalchemy.orm import Session

from .....core.context import Context
from .....core.types import PolicyIntent, PolicyAction, CoreResources
from .....core.interfaces.crud import FieldInterface
from .....core.interfaces.policy import PolicyService as PolicyServiceInterface
from ...repository import CrudRepository
from ...validators import (
    validate_field_type_for_creation, validate_field_uniqueness, validate_field_type, validate_field_exists
)
from ...schema import Field
from dynamic_platform.engines.policy.exceptions import AuthorizationError

class FieldCrudEngine(FieldInterface):
    """Service for managing fields within modules"""

    def __init__(self, session: Session, repository: CrudRepository, policy_service: PolicyServiceInterface):
        self.session: Session = session
        self.repository = repository
        self.policy_service = policy_service

    def create_field(self, module_name: str, layout_id: str, name: str, field_type: str,
                    required: bool = False, description: str = None,
                    metadata: Dict[str, Any] = None) -> Field:
        """Create a new field for a module"""
        ctx = Context.current()

        # 1. Get module
        module_obj = self.repository.get_module_by_name(module_name)

        # 2. Policy check (before DB)
        intent = PolicyIntent(
            action=PolicyAction.CREATE,
            resource=CoreResources.FIELD,
            module_id=module_obj.id,
        )
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            raise AuthorizationError("Access denied")

        # 3. Validate field type and required metadata
        validate_field_type_for_creation(field_type, metadata)

        # 4. Get existing fields and validate uniqueness
        fields = self.repository.get_fields_for_module(module_obj.id)
        validate_field_uniqueness(name, fields, module_name)

        # 5. Create field
        field_data = {
            "name": name,
            "type": field_type,
            "required": required,
            "description": description or "",
            "layout_id": layout_id,
            "metadata": metadata or {},
        }
        field_orm = self.repository.create_field(module_obj.id, field_data, ctx.user_id)
        return field_orm

    def get_fields_for_module(self, module_name: str) -> List[Field]:
        """Get all fields for a module"""
        module_obj = self.repository.get_module_by_name(module_name)
        return self.repository.get_fields_for_module(module_obj.id)

    def update_field(self, module_name: str, field_name: str,
                    field_type: str = None, required: bool = None,
                    description: str = None, metadata: str = None) -> Field:
        """Update a field"""
        ctx = Context.current()

        # 1. Get module and field
        module_obj = self.repository.get_module_by_name(module_name)
        fields = self.repository.get_fields_for_module(module_obj.id)
        field_obj = validate_field_exists(field_name, fields, module_name)

        # 2. Policy check (before DB)
        intent = PolicyIntent(
            action=PolicyAction.UPDATE,
            resource=CoreResources.FIELD,
            module_id=module_obj.id,
            field_name=field_name,
        )
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            raise AuthorizationError("Access denied")

        # 3. Validate field type if provided
        if field_type is not None:
            validate_field_type(field_type)

        # 4. Update field
        updated_field = self.repository.update_field(
            field_obj.id, field_type, required, description, metadata, ctx.user_id
        )
        return updated_field

    def delete_field(self, module_name: str, field_name: str) -> None:
        """Delete a field from a module"""
        # 1. Get module and field
        module_obj = self.repository.get_module_by_name(module_name)
        fields = self.repository.get_fields_for_module(module_obj.id)
        field_obj = validate_field_exists(field_name, fields, module_name)

        # 2. Delete field
        self.session.delete(field_obj)
        self.session.commit()
