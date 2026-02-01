
import os
import sys
import django
from django.conf import settings

# Setup Django environment
sys.path.append('/Users/gc-dev/Documents/plat-test/platform_app')
# Make sure to set the environment variable for settings if not already set, 
# but usually it's handled by manage.py context or we need to set it here.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'platform_adapter.settings') # Adjust if your settings are elsewhere
# Actually, standard Django project structure usually has 'project_name.settings'
# Checking previous steps, manage.py runs `platform_app.settings`.
os.environ['DJANGO_SETTINGS_MODULE'] = 'platform_app.settings'

django.setup()

from dynamic_platform.providers.database import SessionProvider
from dynamic_platform.engines.crud.repository import CrudRepository
from dynamic_platform.engines.crud.service.SqlAlchemyService.formulas import FormulaCrudEngine
from dynamic_platform.engines.crud.service.SqlAlchemyService.fields import FieldCrudEngine
from dynamic_platform.engines.crud.service.SqlAlchemyService.records import RecordCrudEngine
from dynamic_platform.engines.crud.service.SqlAlchemyService.modules import ModuleCrudEngine
from dynamic_platform.core.context import Context
from dynamic_platform.core.container import container
from sqlalchemy.orm import Session

def verify_full_formula_lifecycle():
    print("Verifying Full Formula Lifecycle (Create Field -> Runtime Eval)...")
    
    # Register Session in Container for Validator
    # SessionProvider returns ScopedSession via __new__
    container.register(Session, factory=lambda: SessionProvider())

    # Mock EventBus
    from dynamic_platform.core.interfaces.events import EventBus
    class MockEventBus(EventBus):
        def __init__(self):
            pass
        def publish(self, event_type: str, payload: dict):
            pass
        def subscribe(self, event_type: str, handler: callable):
            pass
            
    container.register(EventBus, factory=lambda: MockEventBus())

    # Set Mock Context
    Context.set(tenant_id="default", user_id="system", roles=[], source="test", schema_name="test")
    
    # Resolve session
    session = container.resolve(Session)()
    repository = CrudRepository(session)
    field_service = FieldCrudEngine(session, repository)
    formula_service = FormulaCrudEngine(session, repository, field_service)
    record_service = RecordCrudEngine(session, repository)
    module_service = ModuleCrudEngine(session, repository)
    
    module_name = "MathModule"
    
    # 1. Setup Module
    try:
        module = module_service.create_module(module_name, "Math Ops")
        print(f"Module '{module_name}' created.")
    except Exception:
        # Fetch if exists
        module = module_service.get_module_by_name(module_name)
        print(f"Module '{module_name}' exists.")

    # 2. Setup Fields
    # Operand A (Number)
    try:
        field_a = field_service.create_field(module_name=module_name, layout_id=None, name="val_a", field_type="number")
    except Exception:
        fields = field_service.get_fields_for_module(module_name)
        field_a = next(f for f in fields if f.name == "val_a")
        
    # Operand B (Number)
    try:
        field_b = field_service.create_field(module_name=module_name, layout_id=None, name="val_b", field_type="number")
    except Exception:
        fields = field_service.get_fields_for_module(module_name)
        field_b = next(f for f in fields if f.name == "val_b")

    # Formula Field (Sum)
    try:
        field_sum = field_service.create_field(module_name=module_name, layout_id=None, name="sum_result", field_type="formula", 
                                              metadata={"expression": "TEMP"}) # Metadata required for validation but value ignored?
                                              # Actually validator checks 'expression' in metadata for creation?
                                              # See validators.py: validate_field_type_for_creation -> checks 'expression'
    except Exception as e:
        # If it exists
        try:
            fields = field_service.get_fields_for_module(module_name)
            field_sum = next(f for f in fields if f.name == "sum_result")
        except:
             print(f"Failed to get/create formula field: {e}")
             return

    # 3. Define Formula: SUM = ADD(val_a, val_b)
    # We need to manually link the formula to the field now if we didn't do it via metadata fully?
    # The `create_formula` service creates the database entry for the formula.
    # The field creation just defined the field exists.
    
    # Check if formula exists
    existing_formula = formula_service.get_formula_for_field(field_sum.id)
    if existing_formula:
        print("Formula definition exists. Updating...")
        formula_service.update_formula(existing_formula.id, f"ADD({module_name}.val_a, {module_name}.val_b)", "number")
    else:
        print("Creating formula definition...")
        formula_service.create_formula(module_name, "sum_result", f"ADD({module_name}.val_a, {module_name}.val_b)", "number")

    # 4. Create Record
    print("Creating record with values 10 and 20...")
    record = record_service.create(module_name, {"val_a": 10, "val_b": 20})
    print(f"Record created: {record.id}")
    
    # 5. Read Record (Should have persisted formula value)
    print("Reading record...")
    fetched_record = record_service.read(module_name, record.id)
    
    print(f"Fetched Data: {fetched_record.data}")
    
    sum_val = fetched_record.data.get("sum_result")
    print(f"Formula Result (ADD): {sum_val}")
    
    if float(sum_val) == 30.0:
        print("SUCCESS: 10 + 20 = 30")
    else:
        print(f"FAILURE: Expected 30, got {sum_val}")

    # 6. Test Update (Should recalculate formula)
    print("Updating value val_a to 20...")
    record_service.update(module_name, record.id, {"val_a": 20})
    
    fetched_record_2 = record_service.read(module_name, record.id)
    sum_val_2 = fetched_record_2.data.get("sum_result")
    print(f"Formula Result after Update (20 + 20): {sum_val_2}")
    
    if float(sum_val_2) == 40.0:
        print("SUCCESS: 20 + 20 = 40")
    else:
        print(f"FAILURE: Expected 40, got {sum_val_2}")

    # 7. Test Literal Formula Update (Persistence Check)
    # Updating the formula definition won't auto-update existing records unless we trigger an update on them.
    # The requirement says: "Formula is computed at WRITE time".
    # So if we change the formula definition, existing records become stale until updated.
    # We can trigger a dummy update or standard update.
    
    print("Updating formula to ADD(val_a, 100)...")
    existing_formula = formula_service.get_formula_for_field(field_sum.id)
    formula_service.update_formula(existing_formula.id, f"ADD({module_name}.val_a, 100)", "number")
    
    # Trigger update on record to reflect new formula
    print("Triggering record update to re-calc formula...")
    record_service.update(module_name, record.id, {}) 
    
    fetched_record_3 = record_service.read(module_name, record.id)
    sum_val_3 = fetched_record_3.data.get("sum_result")
    print(f"Formula Result (ADD Literal): {sum_val_3}")
    
    if float(sum_val_3) == 120.0: # val_a is 20 now, + 100 = 120
        print("SUCCESS: 20 + 100 = 120")
    else:
        print(f"FAILURE: Expected 120, got {sum_val_3}")

    # 8. Test Input Rejection
    print("Testing Input Rejection...")
    try:
        record_service.create(module_name, {"sum_result": 999})
        print("FAILURE: Formula input was accepted (Should be rejected)")
    except Exception as e:
        if "Formula fields cannot be set" in str(e):
             print("SUCCESS: Formula input rejected")
        else:
             print(f"FAILURE: Formula input rejected but with wrong error: {e}")

    # 9. Test Persistence (Bypass Service)
    print("Testing Persistence vs Runtime Eval...")
    col_name = field_sum.column_name
    print(f"Formula stored in column: {col_name}")
    
    # Manually update DB with a dummy value (999.0)
    repository.update_record(record.id, {col_name: "999.0"}, "test_system")
    
    # Read via Service
    r_check = record_service.read(module_name, record.id)
    val_check = r_check.data.get("sum_result")
    print(f"Read Value: {val_check}")
    
    if float(val_check) == 999.0:
         print("SUCCESS: Read returned persisted value (999.0)")
    else:
         print(f"FAILURE: Read returned computed value ({val_check}) instead of persisted (999.0)")

    # List via Service
    l_check = record_service.list(module_name)
    val_list_check = l_check[0].data.get("sum_result")
    print(f"List Value: {val_list_check}")
    
    if float(val_list_check) == 999.0:
         print("SUCCESS: List returned persisted value (999.0)")
    else:
         print(f"FAILURE: List returned computed value ({val_list_check}) instead of persisted (999.0)")

if __name__ == "__main__":
    verify_full_formula_lifecycle()
