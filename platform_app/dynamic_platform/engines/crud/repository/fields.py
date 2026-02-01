from sqlalchemy import select, update, and_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from typing import List, Dict, Any
import uuid

from ..schema import Module, Field, MAX_COLUMNS
from ..exceptions import FieldNotFound, FieldAlreadyExists, ColumnLimitExceeded

class FieldRepositoryMixin:
    def __init__(self, session: Session):
        self.session = session

    def create_field(self, module_id: str, field_data: Dict[str, Any], user_id: str = "") -> Field:
        """Create a new field for a module"""
        field_name = field_data["name"]

        # Check if field already exists
        existing = self.session.execute(
            select(Field).where(
                and_(Field.module_id == module_id, Field.name == field_name)
            )
        ).scalar_one_or_none()

        if existing:
            module = self.session.execute(
                select(Module).where(Module.id == module_id)
            ).scalar_one_or_none()
            module_name = module.name if module else "unknown"
            raise FieldAlreadyExists(field_name, module_name)

        # Find next available column
        existing_columns = self.session.execute(
            select(Field.column_name).where(
                and_(Field.module_id == module_id, Field.column_name.isnot(None))
            )
        ).scalars().all()

        # Extract column numbers
        used_numbers = set()
        for col in existing_columns:
            if col and col.startswith('column_'):
                try:
                    num = int(col[7:])  # Remove 'column_' prefix
                    used_numbers.add(num)
                except ValueError:
                    continue

        # Find next available column
        max_columns = MAX_COLUMNS
        next_column = None
        for i in range(1, max_columns + 1):
            if i not in used_numbers:
                next_column = f"column_{i}"
                break

        if not next_column:
            module = self.session.execute(
                select(Module).where(Module.id == module_id)
            ).scalar_one_or_none()
            module_name = module.name if module else "unknown"
            raise ColumnLimitExceeded(module_name)

        now = datetime.utcnow()
        layout_id = field_data.get("layout_id", "")
        field = Field(
            id=str(uuid.uuid4()),
            module_id=module_id,
            layout_id=layout_id,
            name=field_name,
            type=field_data["type"],
            description=field_data.get("description", ""),
            column_name=next_column,
            required=field_data.get("required", False),
            default_value=field_data.get("default_value", ""),
            validation_rules=field_data.get("validation_rules", ""),
            field_metadata=str(field_data.get("metadata", "")),
            display_order=field_data.get("display_order", 0),
            is_active=True,
            created_at=now,
            updated_at=now,
            created_by=user_id,
            updated_by=user_id,
        )

        try:
            self.session.add(field)
            self.session.commit()
            self.session.refresh(field)
            return field
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to create field: {str(e)}")

    def get_fields_for_module(self, module_id: str) -> List[Field]:
        """Fetch all active fields for a module"""
        return list(self.session.execute(
            select(Field).where(
                and_(Field.module_id == module_id, Field.is_active == True)
            ).order_by(Field.display_order)
        ).scalars().all())

    def get_field_by_name(self, module_id: str, field_name: str) -> Field:
        """Fetch a specific field by name"""
        field = self.session.execute(
            select(Field).where(
                and_(
                    Field.module_id == module_id,
                    Field.name == field_name,
                    Field.is_active == True
                )
            )
        ).scalar_one_or_none()

        if not field:
            module = self.session.execute(
                select(Module).where(Module.id == module_id)
            ).scalar_one_or_none()
            module_name = module.name if module else "unknown"
            raise FieldNotFound(field_name, module_name)
        return field

    def update_field(self, field_id: str, field_type: str = None, required: bool = None,
                    description: str = None, metadata: str = None, user_id: str = "") -> Field:
        """Update a field"""
        now = datetime.utcnow()
        update_data = {'updated_at': now, 'updated_by': user_id}

        if field_type is not None:
            update_data['type'] = field_type
        if required is not None:
            update_data['required'] = required
        if description is not None:
            update_data['description'] = description
        if metadata is not None:
            update_data['field_metadata'] = metadata

        try:
            stmt = update(Field).where(Field.id == field_id).values(**update_data)
            result = self.session.execute(stmt)
            self.session.commit()

            if result.rowcount == 0:
                raise FieldNotFound("unknown", "unknown")

            # Return updated field
            return self.session.execute(select(Field).where(Field.id == field_id)).scalar_one()
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to update field: {str(e)}")
