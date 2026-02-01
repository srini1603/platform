# engines/crud/exceptions.py
from typing import List

class CrudException(Exception):
    """Base exception for CRUD operations"""
    pass


class ModuleNotFound(CrudException):
    """Raised when a module is not found"""
    def __init__(self, module_name: str):
        self.module_name = module_name
        super().__init__(f"Module '{module_name}' not found")


class ModuleAlreadyExists(CrudException):
    """Raised when attempting to create a module that already exists"""
    def __init__(self, module_name: str):
        self.module_name = module_name
        super().__init__(f"Module '{module_name}' already exists")


class FieldNotFound(CrudException):
    """Raised when a field is not found"""
    def __init__(self, field_name: str, module_name: str):
        self.field_name = field_name
        self.module_name = module_name
        super().__init__(f"Field '{field_name}' not found in module '{module_name}'")


class FieldAlreadyExists(CrudException):
    """Raised when attempting to create a field that already exists"""
    def __init__(self, field_name: str, module_name: str):
        self.field_name = field_name
        self.module_name = module_name
        super().__init__(f"Field '{field_name}' already exists in module '{module_name}'")


class ValidationError(CrudException):
    """Raised when validation fails"""
    def __init__(self, message: str, field_name: str = None):
        self.field_name = field_name
        super().__init__(message)


class ColumnLimitExceeded(CrudException):
    """Raised when maximum column limit is exceeded"""
    def __init__(self, module_name: str):
        self.module_name = module_name
        super().__init__(f"Maximum column limit (50) exceeded for module '{module_name}'")


class RecordNotFound(CrudException):
    """Raised when a record is not found"""
    def __init__(self, record_id: str, module_name: str):
        self.record_id = record_id
        self.module_name = module_name
        super().__init__(f"Record '{record_id}' not found in module '{module_name}'")


class ModuleDeletionNotAllowed(CrudException):
    """Raised when attempting to delete a module that has records"""
    def __init__(self, module_name: str):
        self.module_name = module_name
        super().__init__(f"Module '{module_name}' cannot be deleted as it contains records")


class PicklistNotFound(CrudException):
    """Raised when a picklist is not found"""
    def __init__(self, picklist_id: str, field_name: str = None, module_name: str = None):
        self.picklist_id = picklist_id
        self.field_name = field_name
        self.module_name = module_name
        if field_name and module_name:
            super().__init__(f"Picklist '{picklist_id}' not found for field '{field_name}' in module '{module_name}'")
        else:
            super().__init__(f"Picklist '{picklist_id}' not found")


class InvalidPicklistValue(CrudException):
    """Raised when picklist value is invalid"""
    def __init__(self, invalid_ids: List[str], field_name: str, module_name: str):
        self.invalid_ids = invalid_ids
        self.field_name = field_name
        self.module_name = module_name
        super().__init__(f"Invalid picklist IDs {invalid_ids} for field '{field_name}' in module '{module_name}'")


class PicklistFieldMismatch(CrudException):
    """Raised when picklist belongs to different field"""
    def __init__(self, picklist_id: str, expected_field_id: str, actual_field_id: str):
        self.picklist_id = picklist_id
        self.expected_field_id = expected_field_id
        self.actual_field_id = actual_field_id
        super().__init__(f"Picklist '{picklist_id}' belongs to field '{actual_field_id}', expected '{expected_field_id}'")


class LayoutNotFound(CrudException):
    """Raised when a layout is not found"""
    def __init__(self, layout_id: str):
        self.layout_id = layout_id
        super().__init__(f"Layout '{layout_id}' not found")


class LayoutAlreadyExists(CrudException):
    """Raised when attempting to create a layout that already exists"""
    def __init__(self, layout_name: str, module_name: str):
        self.layout_name = layout_name
        self.module_name = module_name
        super().__init__(f"Layout '{layout_name}' already exists in module '{module_name}'")


class FormulaNotFound(CrudException):
    """Raised when a formula is not found"""
    def __init__(self, formula_id: str):
        self.formula_id = formula_id
        super().__init__(f"Formula '{formula_id}' not found")