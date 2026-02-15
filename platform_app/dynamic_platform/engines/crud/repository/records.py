from sqlalchemy import select, update, delete, and_, desc
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from typing import List, Dict, Any, Optional
import uuid

from ..schema import Record, Field, RelatedRecord
from ..exceptions import RecordNotFound
from ..mappers import map_columns_to_data

class RecordRepositoryMixin:
    def __init__(self, session: Session):
        self.session = session

    # Abstract method required
    def get_fields_for_module(self, module_id: str) -> List[Field]:
        raise NotImplementedError("This method should be implemented by FieldRepositoryMixin")

    def insert_record(self, module_id: str, column_data: Dict[str, Any], user_id: str) -> Record:
        """Insert a new record with column data"""
        record_id = str(uuid.uuid4())
        now = datetime.utcnow()

        record = Record(
            id=record_id,
            module_id=module_id,
            created_at=now,
            updated_at=now,
            created_by=user_id,
            updated_by=user_id,
            **column_data
        )

        try:
            self.session.add(record)
            self.session.commit()
            self.session.refresh(record)
            return record
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to insert record: {str(e)}")

    def update_record(self, record_id: str, column_data: Dict[str, Any], user_id: str) -> Record:
        """Update an existing record"""
        now = datetime.utcnow()
        column_data['updated_at'] = now
        column_data['updated_by'] = user_id

        try:
            stmt = update(Record).where(Record.id == record_id).values(**column_data)
            result = self.session.execute(stmt)
            self.session.commit()

            if result.rowcount == 0:
                raise RecordNotFound(record_id, "unknown")

            # Return updated record
            return self.get_record_by_id(record_id)
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to update record: {str(e)}")

    def get_record_by_id(self, record_id: str) -> Record:
        """Fetch a record by ID"""
        record = self.session.execute(
            select(Record).where(Record.id == record_id)
        ).scalar_one_or_none()
        if not record:
            raise RecordNotFound(record_id, "unknown")
        return record

    def get_record(self, module_id: str, record_id: str) -> Record:
        """Fetch a record by module and record ID"""
        record = self.session.execute(
            select(Record).where(
                and_(Record.module_id == module_id, Record.id == record_id)
            )
        ).scalar_one_or_none()
        if not record:
            raise RecordNotFound(record_id, "unknown")
        return record

    def list_records(self, module_id: str, filters: Dict[str, Any] = None,
                    page: int = 1, page_size: int = 50,
                    record_filter: Optional[Any] = None) -> List[Record]:
        """List records with optional filters, pagination, and policy record_filter."""
        conditions = [Record.module_id == module_id]
        if record_filter is not None:
            conditions.append(record_filter)

        if filters:
            # Get fields to map field names to column names
            fields = self.get_fields_for_module(module_id)
            field_map = {field.name: field for field in fields}

            # Apply filters using field-to-column mapping
            for field_name, value in filters.items():
                if field_name in field_map:
                    field = field_map[field_name]
                    column_name = field.column_name

                    # Add condition based on field type
                    if field.type.lower() in ['number', 'integer']:
                        try:
                            num_value = float(value)
                            conditions.append(getattr(Record, column_name) == str(num_value))
                        except (ValueError, TypeError):
                            continue
                    elif field.type.lower() == 'boolean':
                        bool_str = 'true' if value else 'false'
                        conditions.append(getattr(Record, column_name) == bool_str)
                    else:
                        # String/text search
                        if isinstance(value, str):
                            conditions.append(getattr(Record, column_name).contains(value))

        stmt = select(Record).where(and_(*conditions)).order_by(
            desc(Record.updated_at)
        ).limit(page_size).offset((page - 1) * page_size)

        return list(self.session.execute(stmt).scalars().all())

    def delete_record(self, module_id: str, record_id: str) -> None:
        """Delete a record by ID"""
        stmt = delete(Record).where(
            and_(Record.module_id == module_id, Record.id == record_id)
        )
        result = self.session.execute(stmt)
        self.session.commit()

        if result.rowcount == 0:
            raise RecordNotFound(record_id, "unknown")

    def search(self, module_id: str, query: Dict[str, Any], limit: int = 100, offset: int = 0,
               record_filter: Optional[Any] = None) -> List[Dict[str, Any]]:
        """Search records based on field values, with optional policy record_filter."""
        try:
            # Get field definitions
            fields = self.session.query(Field).filter(Field.module_id == module_id).all()
            field_map = {field.name: field for field in fields}

            # Build dynamic where conditions
            conditions = [Record.module_id == module_id]
            if record_filter is not None:
                conditions.append(record_filter)

            for field_name, search_value in query.items():
                if field_name in field_map:
                    field = field_map[field_name]
                    column_name = field.column_name

                    # Add condition based on field type
                    if field.type.lower() in ['number', 'integer']:
                        try:
                            num_value = float(search_value)
                            conditions.append(getattr(Record, column_name) == str(num_value))
                        except (ValueError, TypeError):
                            continue
                    elif field.type.lower() == 'boolean':
                        bool_str = 'true' if search_value else 'false'
                        conditions.append(getattr(Record, column_name) == bool_str)
                    else:
                        # String/text search
                        if isinstance(search_value, str):
                            conditions.append(getattr(Record, column_name).contains(search_value))

            stmt = select(Record).where(and_(*conditions)).limit(limit).offset(offset)
            results = self.session.execute(stmt).scalars().all()

            records = []
            for record in results:
                data = map_columns_to_data(record, fields)
                records.append({
                    "id": record.id,
                    "module_id": record.module_id,
                    "data": data,
                    "created_at": record.created_at.isoformat(),
                    "updated_at": record.updated_at.isoformat(),
                    "created_by": record.created_by,
                    "updated_by": record.updated_by,
                })

            return records
        except Exception as e:
            raise ValueError(f"Failed to search records: {str(e)}")

    def add_relationship(self, module_id: str, record_id: str, related_module_id: str,
                        related_record_id: str, relationship_type: str, display_value: str = "",
                        user_id: str = "") -> Dict[str, Any]:
        """Add a relationship between records"""
        relationship_id = str(uuid.uuid4())
        now = datetime.utcnow()

        relationship = RelatedRecord(
            id=relationship_id,
            module_id=module_id,
            record_id=record_id,
            related_module_id=related_module_id,
            related_record_id=related_record_id,
            relationship_type=relationship_type,
            display_value=display_value,
            created_at=now,
            created_by=user_id,
        )

        try:
            self.session.add(relationship)
            self.session.commit()
            self.session.refresh(relationship)

            return {
                "id": relationship.id,
                "module_id": relationship.module_id,
                "record_id": relationship.record_id,
                "related_module_id": relationship.related_module_id,
                "related_record_id": relationship.related_record_id,
                "relationship_type": relationship.relationship_type,
                "display_value": relationship.display_value,
                "created_at": relationship.created_at.isoformat(),
            }
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to add relationship: {str(e)}")

    def get_related_records(self, module_id: str, record_id: str, related_module_id: str = None) -> List[Dict[str, Any]]:
        """Get related records for a given record"""
        try:
            conditions = [
                RelatedRecord.module_id == module_id,
                RelatedRecord.record_id == record_id
            ]

            if related_module_id:
                conditions.append(RelatedRecord.related_module_id == related_module_id)

            stmt = select(RelatedRecord).where(and_(*conditions))
            results = self.session.execute(stmt).scalars().all()

            return [
                {
                    "id": rel.id,
                    "module_id": rel.module_id,
                    "record_id": rel.record_id,
                    "related_module_id": rel.related_module_id,
                    "related_record_id": rel.related_record_id,
                    "relationship_type": rel.relationship_type,
                    "display_value": rel.display_value,
                    "created_at": rel.created_at.isoformat(),
                }
                for rel in results
            ]
        except Exception as e:
            raise ValueError(f"Failed to get related records: {str(e)}")
