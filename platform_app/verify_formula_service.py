
import os
import sys
import django
from django.conf import settings

# Setup Django environment
sys.path.append('/Users/gc-dev/Documents/plat-test/platform_app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'platform_app.settings')
django.setup()

from dynamic_platform.core.container import container
from dynamic_platform.engines.crud.service.SqlAlchemyService.formulas import FormulaCrudEngine
from dynamic_platform.engines.crud.service.SqlAlchemyService.fields import FieldCrudEngine
from dynamic_platform.providers.database import SessionProvider
from dynamic_platform.engines.crud.repository import CrudRepository
from dynamic_platform.engines.crud.service.SqlAlchemyService import FormulaCrudEngine
from dynamic_platform.core.context import Context

def verify_formula_service():
    print("Verifying Formula Service...")
    
    # Set Mock Context
    Context.set(tenant_id="default", user_id="system", roles=[], source="test")
    
    session = SessionProvider()
    repository = CrudRepository(session)
    field_service = FieldCrudEngine(session, repository)
    formula_service = FormulaCrudEngine(session, repository, field_service)
    
    module_name = "FormulaServiceTest"
    field_name = "calc_field"
    
    # helper to ensure module/field
    try:
        repo_module = repository.get_module_by_name(module_name)
    except:
        repo_module = repository.create_module(module_name, "desc", "system")
        
    try:
        fields = repository.get_fields_for_module(repo_module.id)
        field_obj = next((f for f in fields if f.name == field_name), None)
        if not field_obj:
            field_obj = repository.create_field(repo_module.id, {
                "name": field_name, 
                "type": "formula", 
                "column_name": "col_1",
                "layout_id": None # Nullable now
            }, "system")
    except Exception as e:
        print(f"Setup failed: {e}")
        return

    print(" Creating Formula...")
    try:
        formula = formula_service.create_formula(
            module_name=module_name,
            field_name=field_name,
            formula="SUM(1, 2)",
            return_type="number",
            decimal_places=2
        )
        print(f" Formula Created: ID={formula.id}, Formula={formula.formula}")
        
        print(" Updating Formula...")
        updated = formula_service.update_formula(
            formula_id=formula.id,
            formula="SUM(3, 4)"
        )
        print(f" Formula Updated: {updated.formula}")
        
        print(" Getting Formula...")
        fetched = formula_service.get_formula_for_field(field_obj.id)
        print(f" Formula Fetched: {fetched.id}")
        
        # print(" Deleting Formula...")
        # formula_service.delete_formula(formula.id)
        # print(" Formula Deleted")
        
        print("SUCCESS: Formula Service Verified")
        
    except Exception as e:
        print(f"FAILURE: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    verify_formula_service()
