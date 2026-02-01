from abc import ABC, abstractmethod
from typing import Any, Dict, List
from ..types import Record
from dynamic_platform.engines.crud.schema import Field, Module, Layout , Formula , PickList

class RecordInterface(ABC):
    """Interface for record CRUD operations"""
    @abstractmethod
    def create(self, module: str, data: Dict[str, Any]) -> Record:
        """Create a new record with the provided data."""
        pass

    @abstractmethod
    def read(self, module: str, record_id: str) -> Record:
        """Read and return the record with the specified ID."""
        pass

    @abstractmethod
    def update(self, module: str, record_id: str, data: Dict[str, Any]) -> Record:
        """Update the record with the specified ID using the provided data."""
        pass

    @abstractmethod
    def delete(self, module: str, record_id: str) -> None:
        """Delete the record with the specified ID."""
        pass

    @abstractmethod
    def list(self, module: str, filters: Dict[str, Any] = None,
             page: int = 1, page_size: int = 50) -> List[Record]:
        """List records with optional filters and pagination."""
        pass

    @abstractmethod
    def search(self, module: str, query: Dict[str, Any], limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Search records based on field values with advanced querying."""
        pass

class ModuleInterface(ABC):
    """Interface for module management operations"""

    @abstractmethod
    def create_module(self, name: str, description: str = None) -> Module:
        """Create a new module"""
        pass

    @abstractmethod
    def get_module_by_name(self, name: str) -> Module:
        """Get module by name"""
        pass

    @abstractmethod
    def list_modules(self) -> List[Module]:
        """List all modules"""
        pass

    @abstractmethod
    def delete_module(self, name: str) -> None:
        """Delete a module if it has no records"""
        pass

class FieldInterface(ABC):
    """Interface for field management operations"""

    @abstractmethod
    def create_field(self, module_name: str,layout_id:str,name: str, field_type: str,
                    required: bool = False, description: str = None,
                    metadata: Dict[str, Any] = None) -> Field:
        """Create a new field for a module"""
        pass

    @abstractmethod
    def get_fields_for_module(self, module_name: str) -> List[Field]:
        """Get all fields for a module"""
        pass

    @abstractmethod
    def update_field(self, module_name: str, field_name: str,
                    field_type: str = None, required: bool = None,
                    description: str = None, metadata: str = None) -> Field:
        """Update a field"""
        pass

    @abstractmethod
    def delete_field(self, module_name: str, field_name: str) -> None:
        """Delete a field from a module"""
        pass


class PicklistInterface(ABC):
    """Interface for picklist management operations"""

    @abstractmethod
    def create_picklist(self, module_name: str, field_name: str, payload: Dict[str, Any]) -> PickList:
        """Create a new picklist option"""
        pass

    @abstractmethod
    def update_picklist(self, picklist_id: str, payload: Dict[str, Any]) -> PickList:
        """Update a picklist option"""
        pass

    @abstractmethod
    def list_picklists(self, module_name: str, field_name: str) -> List[PickList]:
        """List all picklist options for a field"""
        pass

    @abstractmethod
    def search_picklists(self, field_name: str, query: str) -> List[PickList]:
        """Search picklist options by value"""
        pass

    @abstractmethod
    def delete_picklist(self, picklist_id: str) -> None:
        """Delete a picklist option"""
        pass


class LayoutInterface(ABC):
    """Interface for layout management operations"""

    @abstractmethod
    def create_layout(self, module_name: str, name: str, description: str = None, is_default: bool = False) -> Layout:
        """Create a new layout"""
        pass

    @abstractmethod
    def get_layout(self, layout_id: str) -> Layout:
        """Get layout by ID"""
        pass

    @abstractmethod
    def list_layouts(self, module_name: str) -> List[Layout]:
        """List all layouts for a module"""
        pass

    @abstractmethod
    def update_layout(self, layout_id: str, name: str = None, description: str = None, is_default: bool = None) -> Layout:
        """Update a layout"""
        pass

    @abstractmethod
    def delete_layout(self, layout_id: str) -> None:
        """Delete a layout"""
        pass

class FormulaInterface(ABC):
    """Interface for formula management operations"""

    @abstractmethod
    def create_formula(self, module_name: str, field_name: str, formula: str, return_type: str, decimal_places: int = None) -> Formula:
        """Create a new formula"""
        pass

    @abstractmethod
    def update_formula(self, formula_id: str, formula: str = None, return_type: str = None, decimal_places: int = None) -> Formula:
        """Update a formula"""
        pass

    @abstractmethod
    def delete_formula(self, formula_id: str) -> None:
        """Delete a formula"""
        pass

    @abstractmethod
    def get_formula_for_field(self, field_id: str) -> Formula:
        """Get formula for a field"""
        pass