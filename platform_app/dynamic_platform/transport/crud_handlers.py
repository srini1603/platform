# transport/crud_handlers.py
from typing import Dict, Any, List
from ..core.container import container
from ..core.context import Context
from ..core.interfaces.crud import RecordInterface, ModuleInterface, FieldInterface, PicklistInterface
from ..core.types import Record

from ..engines.crud.exceptions import CrudException


def create_record(module: str, body: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a new record.

    Args:
        module: Module name
        body: Request body with field data
        context_info: Context information (tenant_id, user_id, roles, request_id)

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get CRUD service
        crud_service = container.resolve(RecordInterface)

        # Create record
        record = crud_service.create(module, body)

        return {
            "success": True,
            "data": {
                "id": record.id,
                "module": record.module,
                "data": record.data,
                "created_at": record.created_at.isoformat(),
                "updated_at": record.updated_at.isoformat(),
                "created_by": record.created_by,
                "updated_by": record.updated_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def update_record(module: str, record_id: str, body: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update an existing record.

    Args:
        module: Module name
        record_id: Record ID to update
        body: Request body with field data
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get CRUD service
        crud_service = container.resolve(RecordInterface)

        # Update record
        record = crud_service.update(module, record_id, body)

        return {
            "success": True,
            "data": {
                "id": record.id,
                "module": record.module,
                "data": record.data,
                "created_at": record.created_at.isoformat(),
                "updated_at": record.updated_at.isoformat(),
                "created_by": record.created_by,
                "updated_by": record.updated_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def read_record(module: str, record_id: str, context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Read a record by ID.

    Args:
        module: Module name
        record_id: Record ID to read
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get CRUD service
        crud_service = container.resolve(RecordInterface)

        # Read record
        record = crud_service.read(module, record_id)

        return {
            "success": True,
            "data": {
                "id": record.id,
                "module": record.module,
                "data": record.data,
                "created_at": record.created_at.isoformat(),
                "updated_at": record.updated_at.isoformat(),
                "created_by": record.created_by,
                "updated_by": record.updated_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def list_records(module: str, query_params: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    List records with filters and pagination.

    Args:
        module: Module name
        query_params: Query parameters (filters, page, page_size)
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get CRUD service
        crud_service = container.resolve(RecordInterface)

        # Extract parameters
        filters = query_params.get("filters", {})
        page = int(query_params.get("page", 1))
        page_size = int(query_params.get("page_size", 50))

        # List records
        records = crud_service.list(module, filters, page, page_size)

        return {
            "success": True,
            "data": {
                "records": [
                    {
                        "id": record.id,
                        "module": record.module,
                        "data": record.data,
                        "created_at": record.created_at.isoformat(),
                        "updated_at": record.updated_at.isoformat(),
                        "created_by": record.created_by,
                        "updated_by": record.updated_by,
                    }
                    for record in records
                ],
                "page": page,
                "page_size": page_size,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def delete_record(module: str, record_id: str, context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Delete a record by ID.

    Args:
        module: Module name
        record_id: Record ID to delete
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get CRUD service
        crud_service = container.resolve(RecordInterface)

        # Delete record
        crud_service.delete(module, record_id)

        return {
            "success": True,
            "data": {
                "message": f"Record {record_id} deleted successfully"
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }
# Module management handlers

def create_module(name: str, body: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a new module.

    Args:
        name: Module name
        body: Request body with module data (description)
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get module service
        module_service = container.resolve(ModuleInterface)

        # Create module
        description = body.get("description")
        module = module_service.create_module(name, description)

        return {
            "success": True,
            "data": {
                "id": module.id,
                "name": module.name,
                "description": module.description,
                "created_at": module.created_at.isoformat(),
                "updated_at": module.updated_at.isoformat(),
                "created_by": module.created_by,
                "updated_by": module.updated_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def list_modules(context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    List all modules.

    Args:
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get module service
        module_service = container.resolve(ModuleInterface)

        # List modules
        modules = module_service.list_modules()

        return {
            "success": True,
            "data": {
                "modules": [
                    {
                        "id": module.id,
                        "name": module.name,
                        "description": module.description,
                        "created_at": module.created_at.isoformat(),
                        "updated_at": module.updated_at.isoformat(),
                        "created_by": module.created_by,
                        "updated_by": module.updated_by,
                    }
                    for module in modules
                ]
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def delete_module(name: str, context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Delete a module.

    Args:
        name: Module name
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get module service
        module_service = container.resolve(ModuleInterface)

        # Delete module
        module_service.delete_module(name)

        return {
            "success": True,
            "data": {
                "message": f"Module '{name}' deleted successfully"
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


# Field management handlers

def create_field(module_name: str,layout_id:str,body: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a new field for a module.

    Args:
        module_name: Module name
        body: Request body with field data (name, type, required, description)
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get field service
        field_service = container.resolve(FieldInterface)

        # Create field
        field = field_service.create_field(
            module_name=module_name,
            layout_id=layout_id,
            name=body["name"],
            field_type=body["type"],
            required=body.get("required", False),
            description=body.get("description"),
            metadata=body.get("metadata")
        )

        return {
            "success": True,
            "data": {
                "id": field.id,
                "module_id": field.module_id,
                "name": field.name,
                "type": field.type,
                "required": field.required,
                "description": field.description,
                "created_at": field.created_at.isoformat(),
                "updated_at": field.updated_at.isoformat(),
                "created_by": field.created_by,
                "updated_by": field.updated_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def list_fields_for_module(module_name: str, context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    List all fields for a module.

    Args:
        module_name: Module name
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get field service
        field_service = container.resolve(FieldInterface)

        # List fields
        fields = field_service.get_fields_for_module(module_name)

        return {
            "success": True,
            "data": {
                "fields": [
                    {
                        "id": field.id,
                        "module_id": field.module_id,
                        "name": field.name,
                        "type": field.type,
                        "required": field.required,
                        "description": field.description,
                        "created_at": field.created_at.isoformat(),
                        "updated_at": field.updated_at.isoformat(),
                        "created_by": field.created_by,
                        "updated_by": field.updated_by,
                    }
                    for field in fields
                ]
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def update_field(module_name: str, field_name: str, body: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update a field.

    Args:
        module_name: Module name
        field_name: Field name
        body: Request body with field updates (type, required, description)
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get field service
        field_service = container.resolve(FieldInterface)

        # Update field
        field = field_service.update_field(
            module_name=module_name,
            field_name=field_name,
            field_type=body.get("type"),
            required=body.get("required"),
            description=body.get("description"),
            metadata=body.get("metadata")
        )

        return {
            "success": True,
            "data": {
                "id": field.id,
                "module_id": field.module_id,
                "name": field.name,
                "type": field.type,
                "required": field.required,
                "description": field.description,
                "created_at": field.created_at.isoformat(),
                "updated_at": field.updated_at.isoformat(),
                "created_by": field.created_by,
                "updated_by": field.updated_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def delete_field(module_name: str, field_name: str, context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Delete a field from a module.

    Args:
        module_name: Module name
        field_name: Field name
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get field service
        field_service = container.resolve(FieldInterface)

        # Delete field
        field_service.delete_field(module_name, field_name)

        return {
            "success": True,
            "data": {
                "message": f"Field '{field_name}' deleted successfully from module '{module_name}'"
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }

# Picklist handlers

def create_picklist(module_name: str, field_name: str, body: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a new picklist option.

    Args:
        module_name: Module name
        field_name: Field name
        body: Request body with picklist data (value, display_order)
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get picklist service
        picklist_service = container.resolve(PicklistInterface)

        # Create picklist
        picklist_obj = picklist_service.create_picklist(module_name, field_name, body)

        return {
            "success": True,
            "data": {
                "id": picklist_obj.id,
                "value": picklist_obj.value,
                "display_order": picklist_obj.display_order,
                "created_at": picklist_obj.created_at.isoformat(),
                "created_by": picklist_obj.created_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def update_picklist(picklist_id: str, body: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update a picklist option.

    Args:
        picklist_id: Picklist ID
        body: Request body with picklist updates (value, display_order)
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get picklist service
        picklist_service = container.resolve(PicklistInterface)

        # Update picklist
        picklist_obj = picklist_service.update_picklist(picklist_id, body)

        return {
            "success": True,
            "data": {
                "id": picklist_obj.id,
                "value": picklist_obj.value,
                "display_order": picklist_obj.display_order,
                "created_at": picklist_obj.created_at.isoformat(),
                "updated_at": picklist_obj.updated_at.isoformat() if picklist_obj.updated_at else None,
                "created_by": picklist_obj.created_by,
                "updated_by": picklist_obj.updated_by,
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def list_picklists(module_name: str, field_name: str, context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    List all picklist options for a field.

    Args:
        module_name: Module name
        field_name: Field name
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get picklist service
        picklist_service = container.resolve(PicklistInterface)

        # List picklists
        picklists = picklist_service.list_picklists(module_name, field_name)

        return {
            "success": True,
            "data": picklists
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def search_picklists(field_name: str, query_params: Dict[str, Any], context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Search picklist options by value.

    Args:
        field_name: Field name
        query_params: Query parameters (query)
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get picklist service
        picklist_service = container.resolve(PicklistInterface)

        # Search picklists
        query = query_params.get("query", "")
        picklists = picklist_service.search_picklists(field_name, query)

        return {
            "success": True,
            "data": picklists
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }


def delete_picklist(picklist_id: str, context_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Delete a picklist option.

    Args:
        picklist_id: Picklist ID
        context_info: Context information

    Returns:
        Dict suitable for JSON serialization
    """
    try:
        # Set context
        Context.set(
            tenant_id=context_info["tenant_id"],
            user_id=context_info["user_id"],
            roles=context_info["roles"],
            request_id=context_info.get("request_id"),
        )

        # Get picklist service
        picklist_service = container.resolve(PicklistInterface)

        # Delete picklist
        picklist_service.delete_picklist(picklist_id)

        return {
            "success": True,
            "data": {
                "message": f"Picklist {picklist_id} deleted successfully"
            }
        }

    except CrudException as e:
        return {
            "success": False,
            "error": {
                "type": e.__class__.__name__,
                "message": str(e),
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": {
                "type": "InternalError",
                "message": "An unexpected error occurred",
            }
        }
