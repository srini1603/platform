from datetime import datetime, timezone
import uuid
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..schema import Formula
from ..exceptions import FormulaNotFound

class FormulaRepositoryMixin:
    """Repository mixin for Formula operations"""

    def create_formula(self, module_id: str, field_id: str, formula: str, 
                      return_type: str, decimal_places: str = None, user_id: str = "system") -> Formula:
        """Create a new formula"""
        now = datetime.now(timezone.utc)
        formula_id = str(uuid.uuid4())
        
        new_formula = Formula(
            id=formula_id,
            module_id=module_id,
            field_id=field_id,
            formula=formula,
            return_type=return_type,
            decimal_places=decimal_places,
            created_at=now,
            created_by=user_id
        )
        
        self.session.add(new_formula)
        self.session.commit()
        return new_formula

    def update_formula(self, formula_id: str, formula: str = None, 
                      return_type: str = None, decimal_places: str = None, user_id: str = "system") -> Formula:
        """Update an existing formula"""
        formula_obj = self.get_formula_by_id(formula_id)
        
        if formula_obj:
            if formula is not None:
                formula_obj.formula = formula
            if return_type is not None:
                formula_obj.return_type = return_type
            if decimal_places is not None:
                formula_obj.decimal_places = decimal_places
            
            # Note: Formula schema doesn't have updated_at/updated_by? 
            # Checked schema.py: It only has created_at/created_by in the initial user snippet (Step 702).
            # If I should add updated_at, I would need to modify schema first. 
            # For now I will stick to what's defined.
            
            self.session.commit()
            
        return formula_obj

    def get_formula_by_id(self, formula_id: str) -> Formula:
        """Get formula by ID"""
        formula = self.session.query(Formula).filter_by(id=formula_id).first()
        if not formula:
            raise FormulaNotFound(formula_id)
        return formula

    def get_formula_for_field(self, field_id: str) -> Optional[Formula]:
        """Get formula for a specific field"""
        return self.session.query(Formula).filter_by(field_id=field_id).first()

    def get_formulas_by_module_id(self, module_id: str) -> List[Formula]:
        """Get all formulas for a module"""
        return self.session.query(Formula).filter_by(module_id=module_id).all()


    def delete_formula(self, formula_id: str) -> None:
        """Delete a formula"""
        formula = self.get_formula_by_id(formula_id)
        self.session.delete(formula)
        self.session.commit()
