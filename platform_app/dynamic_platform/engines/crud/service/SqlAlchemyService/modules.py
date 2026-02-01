from typing import List
from sqlalchemy.orm import Session

from .....core.context import Context
from .....core.interfaces.crud import ModuleInterface
from ...repository import CrudRepository
from ...validators import validate_module_uniqueness
from ...schema import Module
from ...exceptions import ModuleDeletionNotAllowed

class ModuleCrudEngine(ModuleInterface):
    """Service for managing modules"""

    def __init__(self, session: Session, repository: CrudRepository):
        self.session: Session = session
        self.repository = repository

    def create_module(self, name: str, description: str = None) -> Module:
        """Create a new module"""
        ctx = Context.current()

        # 1. Validate uniqueness
        modules = self.session.query(Module).all()
        validate_module_uniqueness(name, modules)

        # 2. Create module
        module_orm = self.repository.create_module(name, description, ctx.user_id)
        return module_orm

    def get_module_by_name(self, name: str) -> Module:
        """Get module by name"""
        return self.repository.get_module_by_name(name)

    def list_modules(self) -> List[Module]:
        """List all modules"""
        return self.session.query(Module).all()

    def delete_module(self, name: str) -> None:
        """Delete a module if it has no records"""
        ctx = Context.current()

        # 1. Get module
        module_obj = self.repository.get_module_by_name(name)

        # 2. Check if module has records
        record_count = self.repository.count_records_for_module(module_obj.id)
        if record_count > 0:
            raise ModuleDeletionNotAllowed(name)

        # 3. Delete module (cascade will delete fields)
        self.session.delete(module_obj)
        self.session.commit()
