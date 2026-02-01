from sqlalchemy import select, update, and_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, NoResultFound
from datetime import datetime
from typing import List
import uuid

from ..schema import PickList
from ..exceptions import PicklistNotFound

class PicklistRepositoryMixin:
    def __init__(self, session: Session):
        self.session = session

    def create_picklist(self, module_id: str, field_id: str, value: str, display_order: int = 0, user_id: str = "") -> PickList:
        """Create a new picklist option"""
        now = datetime.utcnow()
        picklist_obj = PickList(
            id=str(uuid.uuid4()),
            module_id=module_id,
            field_id=field_id,
            value=value,
            display_order=display_order,
            created_at=now,
            created_by=user_id,
        )

        try:
            self.session.add(picklist_obj)
            self.session.commit()
            self.session.refresh(picklist_obj)
            return picklist_obj
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to create picklist: {str(e)}")

    def update_picklist(self, picklist_id: str, value: str = None, display_order: int = None, user_id: str = "") -> PickList:
        """Update a picklist option"""
        now = datetime.utcnow()
        update_data = {'updated_at': now, 'updated_by': user_id}

        if value is not None:
            update_data['value'] = value
        if display_order is not None:
            update_data['display_order'] = display_order

        try:
            stmt = update(PickList).where(PickList.id == picklist_id).values(**update_data)
            result = self.session.execute(stmt)
            self.session.commit()

            if result.rowcount == 0:
                raise PicklistNotFound(picklist_id)

            # Return updated picklist
            return self.session.execute(select(PickList).where(PickList.id == picklist_id)).scalar_one()
        except IntegrityError as e:
            self.session.rollback()
            raise ValueError(f"Failed to update picklist: {str(e)}")

    def list_picklists(self, module_id: str, field_id: str) -> List[PickList]:
        """List all picklist options for a field"""
        try:
            stmt = select(PickList).where(
                and_(PickList.module_id == module_id, PickList.field_id == field_id)
            ).order_by(PickList.display_order, PickList.value)
            result = self.session.execute(stmt)
            return result.scalars().all()
        except Exception as e:
            raise ValueError(f"Failed to list picklists: {str(e)}")

    def search_picklists(self, field_id: str, query: str) -> List[PickList]:
        """Search picklist options by value"""
        try:
            stmt = select(PickList).where(
                and_(
                    PickList.field_id == field_id,
                    PickList.value.ilike(f"%{query}%")
                )
            ).order_by(PickList.display_order, PickList.value)
            result = self.session.execute(stmt)
            return result.scalars().all()
        except Exception as e:
            raise ValueError(f"Failed to search picklists: {str(e)}")

    def get_picklists_by_ids(self, field_id: str, ids: List[str]) -> List[PickList]:
        """Get picklist options by IDs for a specific field"""
        try:
            stmt = select(PickList).where(
                and_(
                    PickList.field_id == field_id,
                    PickList.id.in_(ids)
                )
            )
            result = self.session.execute(stmt)
            return result.scalars().all()
        except Exception as e:
            raise ValueError(f"Failed to get picklists by IDs: {str(e)}")

    def get_picklist_by_id(self, picklist_id: str) -> PickList:
        """Get a picklist option by ID"""
        try:
            stmt = select(PickList).where(PickList.id == picklist_id)
            result = self.session.execute(stmt)
            picklist_obj = result.scalar_one_or_none()
            if not picklist_obj:
                raise PicklistNotFound(picklist_id)
            return picklist_obj
        except NoResultFound:
            raise PicklistNotFound(picklist_id)
