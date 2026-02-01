from sqlalchemy import select, delete, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from typing import List
import uuid

from ..schema import Module, Record
from ..exceptions import ModuleNotFound, ModuleAlreadyExists, ModuleDeletionNotAllowed

class ModuleRepositoryMixin:
    def __init__(self, session: Session):
        self.session = session

    def create_module(self, name: str, description: str = "", user_id: str = "") -> Module:
        """Create a new module"""
        # Check if module already exists
        existing = self.session.execute(
            select(Module).where(Module.name == name)
        ).scalar_one_or_none()

        if existing:
            raise ModuleAlreadyExists(name)

        now = datetime.utcnow()
        module = Module(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            created_at=now,
            updated_at=now,
            created_by=user_id,
            updated_by=user_id,
        )

        try:
            self.session.add(module)
            self.session.commit()
            self.session.refresh(module)
            return module
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to create module: {str(e)}")

    def get_module_by_name(self, name: str) -> Module:
        """Fetch module by name"""
        module = self.session.execute(
            select(Module).where(Module.name == name)
        ).scalar_one_or_none()

        if not module:
            raise ModuleNotFound(name)
        return module

    def list_modules(self) -> List[Module]:
        """List all modules"""
        return list(self.session.execute(select(Module)).scalars().all())

    def delete_module(self, module_id: str) -> None:
        """Delete a module by ID"""
        # Check if module has records
        record_count = self.session.execute(
            select(func.count(Record.id)).where(Record.module_id == module_id)
        ).scalar()

        if record_count > 0:
            # Get module name for error message
            module = self.session.execute(
                select(Module).where(Module.id == module_id)
            ).scalar_one_or_none()
            module_name = module.name if module else "unknown"

            raise ModuleDeletionNotAllowed(module_name)

        # Delete module (cascade will handle related records)
        result = self.session.execute(
            delete(Module).where(Module.id == module_id)
        )
        self.session.commit()

        if result.rowcount == 0:
            raise ModuleNotFound("unknown")
