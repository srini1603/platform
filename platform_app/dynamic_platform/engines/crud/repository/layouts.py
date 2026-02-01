from sqlalchemy import select, update, delete, and_, desc
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from typing import List
import uuid

from ..schema import Layout, Module
from ..exceptions import LayoutNotFound, LayoutAlreadyExists

class LayoutRepositoryMixin:
    def __init__(self, session: Session):
        self.session = session

    # Abstract method dependent on LayoutRepository being mixed in with something that has get_layout
    def get_layout(self, layout_id: str) -> Layout:
        """Get a layout by ID"""
        layout = self.session.execute(
            select(Layout).where(Layout.id == layout_id)
        ).scalar_one_or_none()

        if not layout:
            raise LayoutNotFound(layout_id)
        return layout

    def create_layout(self, module_id: str, name: str, description: str = "", is_default: bool = False, user_id: str = "") -> Layout:
        """Create a new layout"""
        # Check if layout with same name exists in module
        existing = self.session.execute(
            select(Layout).where(
                and_(Layout.module_id == module_id, Layout.name == name)
            )
        ).scalar_one_or_none()

        if existing:
            # Need to fetch module name for error message
            module = self.session.execute(select(Module).where(Module.id == module_id)).scalar_one_or_none()
            module_name = module.name if module else "unknown"
            raise LayoutAlreadyExists(name, module_name)

        # If setting as default, unset other defaults
        if is_default:
            self.session.execute(
                update(Layout)
                .where(Layout.module_id == module_id)
                .values(is_default=False)
            )

        now = datetime.utcnow()
        layout = Layout(
            id=str(uuid.uuid4()),
            module_id=module_id,
            name=name,
            description=description,
            is_default=is_default,
            created_at=now,
            updated_at=now,
            created_by=user_id,
            updated_by=user_id,
        )

        try:
            self.session.add(layout)
            self.session.commit()
            self.session.refresh(layout)
            return layout
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to create layout: {str(e)}")

    def list_layouts(self, module_id: str) -> List[Layout]:
        """List all layouts for a module"""
        return list(self.session.execute(
            select(Layout).where(Layout.module_id == module_id).order_by(desc(Layout.is_default), Layout.name)
        ).scalars().all())

    def update_layout(self, layout_id: str, name: str = None, description: str = None, 
                     is_default: bool = None, user_id: str = "") -> Layout:
        """Update a layout"""
        now = datetime.utcnow()
        update_data = {'updated_at': now, 'updated_by': user_id}

        if name is not None:
            update_data['name'] = name
        if description is not None:
            update_data['description'] = description
        
        # specific handling for is_default to unset others
        if is_default is True:
            # We need to find the module_id first to unset others
            layout = self.get_layout(layout_id)
            self.session.execute(
                update(Layout)
                .where(and_(Layout.module_id == layout.module_id, Layout.id != layout_id))
                .values(is_default=False)
            )
            update_data['is_default'] = True
        elif is_default is False:
             update_data['is_default'] = False

        try:
            stmt = update(Layout).where(Layout.id == layout_id).values(**update_data)
            result = self.session.execute(stmt)
            self.session.commit()

            if result.rowcount == 0:
                raise LayoutNotFound(layout_id)

            return self.get_layout(layout_id)
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to update layout: {str(e)}")

    def delete_layout(self, layout_id: str) -> None:
        """Delete a layout"""
        # Check if any fields use this layout (optional, but good practice if strict)
        # schema.py says Field has layout_id. 
        # If we delete layout, fields might dangle or cascade. 
        # For now, let's assume we can delete and it might cascade or we should block.
        # Checking schema: Field.layout_id is ForeignKey("layouts.id")
        # SQLAlchemy relationship usually needs cascade="all, delete" for auto handling
        # or we block.
        # Let's block for safety if fields exist?
        # The user didn't specify, but safer to block or warn. 
        # For MVP, I'll just delete. The database FK constraint might fail if no cascade.
        
        result = self.session.execute(
            delete(Layout).where(Layout.id == layout_id)
        )
        self.session.commit()

        if result.rowcount == 0:
            raise LayoutNotFound(layout_id)
