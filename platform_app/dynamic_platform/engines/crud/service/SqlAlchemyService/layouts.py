from typing import List
from sqlalchemy.orm import Session

from .....core.context import Context
from .....core.interfaces.crud import LayoutInterface
from ...repository import CrudRepository
from ...schema import Layout

class LayoutCrudEngine(LayoutInterface):
    """Service for managing layouts"""

    def __init__(self, session: Session, repository: CrudRepository):
        self.session: Session = session
        self.repository = repository

    def create_layout(self, module_name: str, name: str, description: str = None, is_default: bool = False) -> Layout:
        """Create a new layout"""
        ctx = Context.current()

        # 1. Get module (validate existence)
        module_obj = self.repository.get_module_by_name(module_name)

        # 2. Create Layout
        return self.repository.create_layout(
            module_id=module_obj.id,
            name=name,
            description=description,
            is_default=is_default,
            user_id=ctx.user_id
        )

    def get_layout(self, layout_id: str) -> Layout:
        """Get layout by ID"""
        return self.repository.get_layout(layout_id)

    def list_layouts(self, module_name: str) -> List[Layout]:
        """List all layouts for a module"""
        # 1. Get module
        module_obj = self.repository.get_module_by_name(module_name)
        
        # 2. List layouts
        return self.repository.list_layouts(module_obj.id)

    def update_layout(self, layout_id: str, name: str = None, description: str = None, is_default: bool = None) -> Layout:
        """Update a layout"""
        ctx = Context.current()
        return self.repository.update_layout(
            layout_id=layout_id,
            name=name,
            description=description,
            is_default=is_default,
            user_id=ctx.user_id
        )

    def delete_layout(self, layout_id: str) -> None:
        """Delete a layout"""
        self.repository.delete_layout(layout_id)
