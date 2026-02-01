import json
import logging
import os
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseNotFound, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from dynamic_platform.core.container import container
from dynamic_platform.core.interfaces.crud import ModuleInterface, FieldInterface, RecordInterface, PicklistInterface, LayoutInterface

logger = logging.getLogger(__name__)
DEBUG_MODE = os.getenv("PLATFORM_DEBUG", "False").lower() in ("true", "1", "yes")

def log_request(view_name, request):
    if DEBUG_MODE:
        body_preview = request.body.decode('utf-8')[:1000] if request.body else "No Body"
        logger.info(f"PLATFORM_DEBUG: {view_name} - {request.method} {request.path} - Body: {body_preview}")

def get_service(interface):
    try:
        return container.resolve(interface)
    except Exception as e:
        # In a real app, log this
        raise e

@csrf_exempt
@require_http_methods(["POST"])
def create_module(request):
    log_request("create_module", request)
    try:
        data = json.loads(request.body)
        name = data.get("name")
        description = data.get("description")
        
        if not name:
            return HttpResponseBadRequest("Module name is required")
            
        service = get_service(ModuleInterface)
        module = service.create_module(name, description)
        
        return JsonResponse({
            "id": module.id,
            "name": module.name,
            "description": module.description
        }, status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def create_field(request, module_name):
    log_request(f"create_field({module_name})", request)
    try:
        data = json.loads(request.body)
        # create_field(self, module_name: str, name: str, field_type: str,
        #             required: bool = False, description: str = None,
        #             metadata: Dict[str, Any] = None)
        
        service = get_service(FieldInterface)
        field = service.create_field(
            module_name=module_name,
            layout_id=data.get("layout_id"),
            name=data.get("name"),
            field_type=data.get("type"), # 'type' in json, 'field_type' in arg
            required=data.get("required", False),
            description=data.get("description"),
            metadata=data.get("metadata")
        )
        
        return JsonResponse({
            "id": field.id,
            "name": field.name,
            "type": field.type,
            "column_name": field.column_name
        }, status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET", "POST"])
def list_or_create_records(request, module_name):
    log_request(f"list_or_create_records({module_name})", request)
    try:
        service = get_service(RecordInterface)
        
        if request.method == "GET":
            # Parse query params for filters, page, page_size
            page = int(request.GET.get("page", 1))
            page_size = int(request.GET.get("page_size", 50))
            
            # Simple filtering mechanism (needs refinement based on platform capabilities)
            filters = {}
            for key, value in request.GET.items():
                if key not in ["page", "page_size"]:
                    filters[key] = value
            
            records = service.list(module_name, filters, page, page_size)
            
            # Serialize records (assuming they are objects or dicts, interface says 'Record' type which likely maps to ORM object)
            # We need to serialize the SQLAlchemy objects.
            # Usually we'd use a serializer, but here we do manual dict conversion.
            result = []
            for r in records:
                # Basic fields + dynamic fields logic?
                # The Record object has id, etc.
                # Inspecting 'Record' class in schema suggests:
                # id, module_id, created_at, updated_at, created_by, updated_by
                # plus column_1...column_50.
                # The service `create` returns Record.
                # We need to fetch the module definition to map column_X back to field names?
                # Or maybe the Service handles mapping?
                # The interface returns 'Record'.
                # Let's return basics for now.
                
                # Check if Record is a dict or object. 
                # If SQLAlchemy object, we construct dict.
                item = {
                    "id": r.id,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "updated_at": r.updated_at.isoformat() if r.updated_at else None,
                    "created_by": r.created_by,
                    "updated_by": r.updated_by,
                }
                item.update(r.data)
                # We probably want the actual field values here.
                # But without the field mapping, we only see column_X.
                # For this MVP integration, we might just return the raw object or relies on to_dict if it exists.
                # I'll check if Record has to_dict later. For now, manual.
                result.append(item)
                
            return JsonResponse({"results": result, "page": page, "page_size": page_size})
            
        elif request.method == "POST":
            data = json.loads(request.body)
            record = service.create(module_name, data)
            return JsonResponse({"id": record.id, "message": "Record created"}, status=201)
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET", "PUT", "DELETE"])
def record_detail(request, module_name, record_id):
    log_request(f"record_detail({module_name}, {record_id})", request)
    service = get_service(RecordInterface)
    
    try:
        if request.method == "GET":
            record = service.read(module_name, record_id)
            if not record:
                return HttpResponseNotFound()
            
            return JsonResponse({
                "id": record.id,
                "created_at": record.created_at.isoformat() if record.created_at else None
                # Add more fields map
            })
            
        elif request.method == "PUT":
            data = json.loads(request.body)
            record = service.update(module_name, record_id, data)
            return JsonResponse({"id": record.id, "message": "Record updated"})
            
        elif request.method == "DELETE":
            service.delete(module_name, record_id)
            return JsonResponse({"message": "Record deleted"}, status=204)
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)


# Picklist Views

@csrf_exempt
@require_http_methods(["GET", "POST"])
def list_or_create_picklists(request, module_name, field_name):
    log_request(f"list_or_create_picklists({module_name}, {field_name})", request)
    try:
        service = get_service(PicklistInterface)
        
        if request.method == "GET":
            picklists = service.list_picklists(module_name, field_name)
            return JsonResponse({"results": picklists})
            
        elif request.method == "POST":
            data = json.loads(request.body)
            picklist = service.create_picklist(module_name, field_name, data)
            return JsonResponse({
                "id": picklist.id,
                "value": picklist.value,
                "display_order": picklist.display_order,
                "message": "Picklist created"
            }, status=201)
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
@require_http_methods(["PUT", "DELETE"])
def picklist_detail(request, picklist_id):
    log_request(f"picklist_detail({picklist_id})", request)
    try:
        service = get_service(PicklistInterface)
        
        if request.method == "PUT":
            data = json.loads(request.body)
            picklist = service.update_picklist(picklist_id, data)
            return JsonResponse({
                "id": picklist.id,
                "value": picklist.value,
                "display_order": picklist.display_order,
                "message": "Picklist updated"
            })
            
        elif request.method == "DELETE":
            service.delete_picklist(picklist_id)
            return JsonResponse({"message": "Picklist deleted"}, status=204)
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)


# Layout Views

@csrf_exempt
@require_http_methods(["GET", "POST"])
def list_or_create_layouts(request, module_name):
    log_request(f"list_or_create_layouts({module_name})", request)
    try:
        service = get_service(LayoutInterface)
        
        if request.method == "GET":
            layouts = service.list_layouts(module_name)
            result = [{
                "id": l.id, 
                "name": l.name, 
                "description": l.description,
                "is_default": l.is_default,
                "created_at": l.created_at.isoformat()
            } for l in layouts]
            return JsonResponse({"results": result})
            
        elif request.method == "POST":
            data = json.loads(request.body)
            layout = service.create_layout(
                module_name=module_name,
                name=data.get("name"),
                description=data.get("description"),
                is_default=data.get("is_default", False)
            )
            return JsonResponse({
                "id": layout.id,
                "name": layout.name,
                "message": "Layout created"
            }, status=201)
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET", "PUT", "DELETE"])
def layout_detail(request, layout_id):
    log_request(f"layout_detail({layout_id})", request)
    try:
        service = get_service(LayoutInterface)
        
        if request.method == "GET":
            layout = service.get_layout(layout_id)
            return JsonResponse({
                "id": layout.id,
                "name": layout.name,
                "description": layout.description,
                "is_default": layout.is_default,
                "created_at": layout.created_at.isoformat(),
                "updated_at": layout.updated_at.isoformat()
            })
            
        elif request.method == "PUT":
            data = json.loads(request.body)
            layout = service.update_layout(
                layout_id=layout_id,
                name=data.get("name"),
                description=data.get("description"),
                is_default=data.get("is_default")
            )
            return JsonResponse({
                "id": layout.id,
                "name": layout.name,
                "is_default": layout.is_default,
                "message": "Layout updated"
            })
            
        elif request.method == "DELETE":
            service.delete_layout(layout_id)
            return JsonResponse({"message": "Layout deleted"}, status=204)
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)
