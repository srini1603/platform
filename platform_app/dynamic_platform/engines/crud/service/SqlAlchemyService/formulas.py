from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from .....core.context import Context
from .....core.interfaces.crud import FormulaInterface, FieldInterface
from ...repository import CrudRepository
from ...validators import validate_field_exists
from ...schema import Formula
from ...validators import FormulaValidator

class FormulaCrudEngine(FormulaInterface):
    """Service for managing formulas"""

    def __init__(self, session: Session, repository: CrudRepository, field_service: FieldInterface):
        self.session: Session = session
        self.repository = repository
        self.field_service = field_service

    def create_formula(self, module_name: str, field_name: str, formula: str, 
                      return_type: str, decimal_places: int = None) -> Formula:
        """Create a new formula"""
        ctx = Context.current()

        # 1. Validate field exists
        # We need the field ID.
        field_list = self.field_service.get_fields_for_module(module_name)
        field_obj = validate_field_exists(field_name, field_list, module_name)
        
        # 2. Get module
        module_obj = self.repository.get_module_by_name(module_name)
        
        # 3. Validate and Parser Formula
        
        normalized_formula = FormulaValidator.parse_and_validate(formula, module_obj.id)
        
        # 4. Create formula
        # Convert decimal_places to string if present because schema defines it as String(50)?
        # Checking schema.py (Step 779): decimal_places = Column(String(50), nullable=True)
        decimal_places_str = str(decimal_places) if decimal_places is not None else None

        return self.repository.create_formula(
            module_id=module_obj.id,
            field_id=field_obj.id,
            formula=normalized_formula,
            return_type=return_type,
            decimal_places=decimal_places_str,
            user_id=ctx.user_id
        )

    def update_formula(self, formula_id: str, formula: str = None, 
                      return_type: str = None, decimal_places: int = None) -> Formula:
        """Update a formula"""
        ctx = Context.current()
        
        # Validate formula if provided
        normalized_formula = formula
        if formula:
             # Need module_id for validation. Fetch formula first or field?
             # Formula obj has module_id.
             existing = self.repository.get_formula_by_id(formula_id)
             from ...validators import FormulaValidator
             normalized_formula = FormulaValidator.parse_and_validate(formula, existing.module_id)
        
        decimal_places_str = str(decimal_places) if decimal_places is not None else None
        
        return self.repository.update_formula(
            formula_id=formula_id,
            formula=normalized_formula,
            return_type=return_type,
            decimal_places=decimal_places_str,
            user_id=ctx.user_id
        )

    def delete_formula(self, formula_id: str) -> None:
        """Delete a formula"""
        self.repository.delete_formula(formula_id)

    def get_formula_for_field(self, field_id: str) -> Formula:
        """Get formula for a field"""
        # Note: Ideally this service method would take 'field_name' and 'module_name' to be consistent 
        # with other service methods, but the interface says `get_formula_for_field(field_id: str)`.
        # I will respect the interface.
        return self.repository.get_formula_for_field(field_id)
