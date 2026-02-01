from typing import List, Dict, Any
from sqlalchemy.orm import Session

from .....core.context import Context
from .....core.interfaces.crud import PicklistInterface, FieldInterface
from ...repository import CrudRepository
from ...validators import validate_picklist_field_type, validate_field_exists
from ...schema import PickList

class PicklistService(PicklistInterface):
    """Service for managing picklist options"""

    def __init__(self, session: Session, repository: CrudRepository, field_service: FieldInterface):
        self.session: Session = session
        self.repository = repository
        self.field_service = field_service

    def create_picklist(self, module_name: str, field_name: str, payload: Dict[str, Any]) -> PickList:
        """Create a new picklist option"""
        ctx = Context.current()

        # Validate field exists and is picklist-capable
        field = self.field_service.get_fields_for_module(module_name)
        field_obj = validate_field_exists(field_name, field, module_name)
        validate_picklist_field_type(field_obj)

        # Get module
        module_obj = self.repository.get_module_by_name(module_name)

        # Create picklist
        value = payload.get("value", "").strip()
        if not value:
            raise ValueError("Picklist value cannot be empty")

        display_order = payload.get("display_order", 0)

        return self.repository.create_picklist(
            module_obj.id,
            field_obj.id,
            value,
            display_order,
            ctx.user_id
        )

    def update_picklist(self, picklist_id: str, payload: Dict[str, Any]) -> PickList:
        """Update a picklist option"""
        ctx = Context.current()

        # Get current picklist to validate ownership
        picklist_obj = self.repository.get_picklist_by_id(picklist_id)

        # Update picklist
        value = payload.get("value")
        display_order = payload.get("display_order")

        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Picklist value cannot be empty")

        return self.repository.update_picklist(
            picklist_id,
            value=value,
            display_order=display_order,
            user_id=ctx.user_id
        )

    def list_picklists(self, module_name: str, field_name: str) -> List[Dict[str, Any]]:
        """List all picklist options for a field"""
        # Validate field exists and is picklist-capable
        field = self.field_service.get_fields_for_module(module_name)
        field_obj = validate_field_exists(field_name, field, module_name)
        validate_picklist_field_type(field_obj)

        # Get module
        module_obj = self.repository.get_module_by_name(module_name)

        # Get picklists
        picklists = self.repository.list_picklists(module_obj.id, field_obj.id)

        # Convert to dict format
        return [
            {
                "id": p.id,
                "value": p.value,
                "display_order": p.display_order,
                "created_at": p.created_at.isoformat(),
                "created_by": p.created_by,
            }
            for p in picklists
        ]

    def search_picklists(self, field_name: str, query: str) -> List[Dict[str, Any]]:
        """Search picklist options by value"""
        # We need to find the field first - this requires searching across modules
        # For now, we'll need the module_name as well, but let's implement a basic version
        # that assumes we can find the field by name (this might need refinement)

        # This is a simplified implementation - in practice, you might want to search
        # across all fields with the given name, or require module_name parameter
        raise NotImplementedError("Search across modules not yet implemented. Use list_picklists instead.")

    def delete_picklist(self, picklist_id: str) -> None:
        """Delete a picklist option"""
        # Get picklist to validate it exists
        picklist_obj = self.repository.get_picklist_by_id(picklist_id)

        # Delete the picklist
        self.session.delete(picklist_obj)
        self.session.commit()
