from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from .....core.container import container
from .....core.context import Context
from .....core.types import Record, PolicyIntent, PolicyAction, CoreResources
from .....core.interfaces.events import EventBus
from .....core.interfaces.crud import RecordInterface
from .....core.interfaces.policy import PolicyService as PolicyServiceInterface
from ...repository import CrudRepository
from ...validators import validate_module_exists, validate_record_input
from ...mappers import map_fields_to_columns, map_columns_to_data
from ...events import RECORD_CREATED, RECORD_UPDATED, RECORD_DELETED
from ...schema import Module
from dynamic_platform.engines.policy.exceptions import AuthorizationError

class RecordCrudEngine(RecordInterface):
    """Main CRUD service implementing the RecordInterface for records"""

    def __init__(
        self,
        session: Session,
        repository: CrudRepository,
        policy_service: PolicyServiceInterface,
    ):
        self.session: Session = session
        self.repository = repository
        self.policy_service = policy_service

    def _evaluate_record_policy(
        self, action: PolicyAction, module_id: str, record_id: Optional[str] = None
    ):
        """Evaluate policy for record ops; raises AuthorizationError if denied. Returns decision when allowed."""
        intent = PolicyIntent(
            action=action,
            resource=CoreResources.RECORD,
            module_id=module_id,
            record_id=record_id,
        )
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            raise AuthorizationError("Access denied")
        return decision

    def create(self, module: str, data: Dict[str, Any]) -> Record:
        """Create a new record"""
        ctx = Context.current()

        # 1. Get all modules and validate module exists
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)

        # 2. Policy check (before DB)
        self._evaluate_record_policy(PolicyAction.CREATE, module_obj.id)

        # 3. Get fields for the module
        fields = self.repository.get_fields_for_module(module_obj.id)

        # 4. Validate input data (strict string parsing)
        validated_data = validate_record_input(module, data, fields, apply_defaults=True)

        # 5. Evaluate Formulas (Write-Time)
        validated_data = self._evaluate_formulas(module_obj.id, validated_data, fields)

        # 6. Map fields to columns
        column_data = map_fields_to_columns(validated_data, fields)

        # 7. Persist record
        record_orm = self.repository.insert_record(module_obj.id, column_data, ctx.user_id)

        # 8. Build domain object
        domain_record = Record(
            id=record_orm.id,
            module=module,
            data=validated_data,  # Return validated data, not column data
            created_at=record_orm.created_at,
            updated_at=record_orm.updated_at,
            created_by=record_orm.created_by,
            updated_by=record_orm.updated_by,
        )

        # 9. Emit event
        # TODO: Implement event bus
        # event_bus = container.resolve(EventBus)
        # event_bus.publish(
        #     RECORD_CREATED,
        #     {
        #         "module": module,
        #         "record_id": domain_record.id,
        #         "data": domain_record.data,
        #     },
        # )

        return domain_record

    def read(self, module: str, record_id: str) -> Record:
        """Read a record by ID"""
        ctx = Context.current()

        # 1. Get module
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)

        # 2. Policy check (before DB)
        decision = self._evaluate_record_policy(PolicyAction.READ, module_obj.id, record_id)

        # 3. Get record
        record_orm = self.repository.get_record(module_obj.id, record_id)

        # 4. Get fields and map back to data
        fields = self.repository.get_fields_for_module(module_obj.id)
        data = map_columns_to_data(record_orm, fields)

        # 5. Field-level masking
        if decision and (decision.denied_fields or decision.allowed_fields):
            if decision.denied_fields:
                for k in decision.denied_fields:
                    data.pop(k, None)
            if decision.allowed_fields is not None:
                data = {k: v for k, v in data.items() if k in decision.allowed_fields}

        # 6. Build domain object
        return Record(
            id=record_orm.id,
            module=module,
            data=data,
            created_at=record_orm.created_at,
            updated_at=record_orm.updated_at,
            created_by=record_orm.created_by,
            updated_by=record_orm.updated_by,
        )

    def update(self, module: str, record_id: str, data: Dict[str, Any]) -> Record:
        """Update a record"""
        ctx = Context.current()

        # 1. Get module
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)

        # 2. Policy check (before DB)
        self._evaluate_record_policy(PolicyAction.UPDATE, module_obj.id, record_id)

        # 3. Get fields for the module
        fields = self.repository.get_fields_for_module(module_obj.id)

        # 4. Validate input data
        validated_data = validate_record_input(module, data, fields, apply_defaults=False)

        # 5. Merge with existing data and Evaluate Formulas (Write-Time)
        # Fetch current record to merge data for formula calculation
        current_record_orm = self.repository.get_record(module_obj.id, record_id)
        current_data = map_columns_to_data(current_record_orm, fields)
        
        # Merge: current data + new validated data
        merged_data = current_data.copy()
        merged_data.update(validated_data)
        
        # Calculate formulas on merged data
        final_data_with_formulas = self._evaluate_formulas(module_obj.id, merged_data, fields)
        
        # We need to ensure we persist the calculated formula values.
        # We update validated_data with the formula results found in final_data_with_formulas
        for f in fields:
            if f.type == 'formula' and f.name in final_data_with_formulas:
                validated_data[f.name] = final_data_with_formulas[f.name]

        # 6. Map fields to columns
        column_data = map_fields_to_columns(validated_data, fields)

        # 7. Update record
        record_orm = self.repository.update_record(record_id, column_data, ctx.user_id)
        
        # 8. Re-fetch data for response (including formulas)
        # We could use the validated_data, but for consistency with read/list lets re-construct
        # Or just evaluate formulas on the updated data?
        # Better to re-use read logic or manually evaluate.
        # Let's manually evaluate on the result data.
        
        # Merge updated data with existing record data if needed? 
        # But for response we usually return what's in DB.
        # Ideally we should do a fresh read, but let's stick to efficiency.
        # We need the full record to evaluate formulas properly if they depend on unchanged fields.
        # For now, let's assume the client re-fetches or we return what we have.
        # But if a formula depends on a field that wasn't in `data` (partial update), we need the full record.
        # So we should properly re-build the full data dict from record_orm.
        
        # Re-map full data from ORM to ensure we have all fields for formula calc
        full_data = map_columns_to_data(record_orm, fields)
        # Formulas are already calculated and persisted in DB columns during update_record
        
        # 9. Build domain object
        domain_record = Record(
            id=record_orm.id,
            module=module,
            data=full_data,
            created_at=record_orm.created_at,
            updated_at=record_orm.updated_at,
            created_by=record_orm.created_by,
            updated_by=record_orm.updated_by,
        )

        # 10. Emit event
        event_bus = container.resolve(EventBus)
        event_bus.publish(
            RECORD_UPDATED,
            {
                "module": module,
                "record_id": domain_record.id,
                "data": domain_record.data,
            },
        )

        return domain_record

    def delete(self, module: str, record_id: str) -> None:
        """Delete a record"""
        ctx = Context.current()

        # 1. Get module
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)

        # 2. Policy check (before DB)
        self._evaluate_record_policy(PolicyAction.DELETE, module_obj.id, record_id)

        # 3. Delete record
        self.repository.delete_record(module_obj.id, record_id)

        # 4. Emit event
        event_bus = container.resolve(EventBus)
        event_bus.publish(
            RECORD_DELETED,
            {
                "module": module,
                "record_id": record_id,
            },
        )

    def list(self, module: str, filters: Dict[str, Any] = None,
             page: int = 1, page_size: int = 50) -> List[Record]:
        """List records with filters and pagination"""
        ctx = Context.current()

        # 1. Get module
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)

        # 2. Policy check (before DB); list returns empty if deny
        intent = PolicyIntent(
            action=PolicyAction.READ,
            resource=CoreResources.RECORD,
            module_id=module_obj.id,
        )
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            return []
        record_filter = decision.record_filter

        # 3. Get records (with policy record_filter if any)
        record_orms = self.repository.list_records(
            module_obj.id, filters, page, page_size, record_filter=record_filter
        )

        # 4. Get fields for mapping
        fields = self.repository.get_fields_for_module(module_obj.id)
        
        # 5. Build domain objects
        records = []
        for record_orm in record_orms:
            data = map_columns_to_data(record_orm, fields)
            
            records.append(Record(
                id=record_orm.id,
                module=module,
                data=data,
                created_at=record_orm.created_at,
                updated_at=record_orm.updated_at,
                created_by=record_orm.created_by,
                updated_by=record_orm.updated_by,
            ))

        return records

    def search(self, module: str, query: Dict[str, Any], limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Search records based on field values with advanced querying"""
        ctx = Context.current()

        # 1. Get module
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)

        # 2. Policy check (before DB); return empty if deny
        intent = PolicyIntent(
            action=PolicyAction.READ,
            resource=CoreResources.RECORD,
            module_id=module_obj.id,
        )
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            return []
        record_filter = decision.record_filter

        # 3. Get fields for mapping
        fields = self.repository.get_fields_for_module(module_obj.id)

        # 4. Perform search (with policy record_filter if any)
        results = self.repository.search(
            module_obj.id, query, limit, offset, record_filter=record_filter
        )

        return results

    def _evaluate_formulas(self, module_id: str, data: Dict[str, Any], fields: List[Any], formulas: List[Any] = None) -> Dict[str, Any]:
        """
        Evaluate formulas for a record and inject into data.
        """
        if formulas is None:
            formulas = self.repository.get_formulas_by_module_id(module_id)
            
        if not formulas:
            return data

        # Map field_id -> field_obj and field_name
        field_map = {f.id: f for f in fields}
        
        # We need to map field IDs to values in data.
        # Data keys are field names.
        # So we need a map: field_id -> data_value
        id_to_value = {}
        for f in fields:
             if f.name in data:
                 id_to_value[f.id] = data[f.name]
        
        # Regex to parse normalized formula: OP(arg1, arg2)
        import re
        regex = re.compile(r'^([A-Z]{3})\s*\(([^,]+),\s*([^)]+)\)$')
        
        for formula in formulas:
            target_field = field_map.get(formula.field_id)
            if not target_field:
                continue
                
            try:
                # Helper to recursive/simple eval
                # Normalized formula uses UUIDs or literals
                match = regex.match(formula.formula)
                if not match:
                    data[target_field.name] = None
                    continue
                    
                op, arg1, arg2 = match.groups()
                
                def get_val(arg):
                    arg = arg.strip()
                    # Check literal
                    try:
                        return float(arg)
                    except ValueError:
                        pass
                    # Check field ID
                    return id_to_value.get(arg, 0) # Default to 0 if missing/null?

                val1 = get_val(arg1)
                val2 = get_val(arg2)
                
                # Ensure values are numbers for math ops
                # If fields are None, treat as 0 or fail? 
                # Be safe: treat None as 0 for math
                if val1 is None: val1 = 0
                if val2 is None: val2 = 0
                
                # Ensure numeric types
                # Fields might be stored as strings in generic columns if they are Number type?
                # map_columns_to_data usually casts them if typed correctly.
                # Let's ensure float cast
                try:
                    val1 = float(val1)
                    val2 = float(val2)
                except (ValueError, TypeError):
                    data[target_field.name] = None # Error
                    continue

                result = 0
                if op == 'ADD':
                    result = val1 + val2
                elif op == 'SUB':
                    result = val1 - val2
                elif op == 'MUL':
                    result = val1 * val2
                elif op == 'DIV':
                    if val2 == 0:
                         result = None # or Inf? Requirements said validation error at runtime, or handle gracefully?
                         # "Division by zero prevented at runtime"
                    else:
                        result = val1 / val2
                
                # Format result?
                # If success, inject
                data[target_field.name] = result
                
                # Update id_to_value so subsequent formulas could technically use it? 
                # Requirements said "No nested formulas for now", so order doesn't matter.
                
            except Exception:
                data[target_field.name] = None # Fail gracefully
                
        return data
