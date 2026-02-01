from typing import Dict, Any, List
from datetime import datetime, date, time
from decimal import Decimal
import re


from sqlalchemy.orm import Session

from ...core.container import container
# CrudRepository import moved to function scope to avoid circular import
from .schema import Module, Field, FIELD_TYPE_CHOICES , PickList
from .exceptions import InvalidPicklistValue, ModuleNotFound, FieldNotFound, PicklistFieldMismatch, ValidationError, ModuleAlreadyExists, FieldAlreadyExists


def validate_field_type_for_creation(field_type: str, metadata: Dict[str, Any] = None) -> None:
    """
    Validate field type during field creation.
    Ensures field type is in FIELD_TYPE_CHOICES and required metadata is present.
    """
    # Get allowed field types from FIELD_TYPE_CHOICES
    allowed_types = {choice[0] for choice in FIELD_TYPE_CHOICES}

    if field_type not in allowed_types:
        raise ValidationError(
            f"Invalid field type '{field_type}'. Allowed types: {', '.join(sorted(allowed_types))}"
        )

    # Validate required metadata for special field types
    metadata = metadata or {}

    if field_type in ['select', 'multiselect']:
        # Allow empty list for dynamic picklists
        if 'options' not in metadata or not isinstance(metadata['options'], list):
            raise ValidationError(
                f"Field type '{field_type}' requires 'options' metadata with a list of choices"
            )

    elif field_type in ['lookup', 'related_records']:
        if 'related_module' not in metadata or not metadata['related_module']:
            raise ValidationError(
                f"Field type '{field_type}' requires 'related_module' metadata specifying the related module name"
            )

    elif field_type == 'formula':
        if 'expression' not in metadata or not metadata['expression']:
            raise ValidationError(
                "Field type 'formula' requires 'expression' metadata with the formula expression"
            )


def validate_module_exists(module_name: str, modules: List[Module]) -> Module:
    """Validate that a module exists"""
    module_map = {m.name: m for m in modules}
    if module_name not in module_map:
        raise ModuleNotFound(module_name)
    return module_map[module_name]


def validate_module_uniqueness(module_name: str, modules: List[Module]) -> None:
    """Validate that a module name is unique"""
    module_map = {m.name: m for m in modules}
    if module_name in module_map:
        raise ModuleAlreadyExists(module_name)


def validate_field_exists(field_name: str, fields: List[Field], module_name: str) -> Field:
    """Validate that a field exists for the module"""
    field_map = {f.name: f for f in fields}
    if field_name not in field_map:
        raise FieldNotFound(field_name, module_name)
    return field_map[field_name]


def validate_field_uniqueness(field_name: str, fields: List[Field], module_name: str) -> None:
    """Validate that a field name is unique within the module"""
    field_map = {f.name: f for f in fields}
    if field_name in field_map:
        raise FieldAlreadyExists(field_name, module_name)


def validate_field_type(field_type: str) -> None:
    """Validate that the field type is supported using FIELD_TYPE_CHOICES"""
    allowed_types = {choice[0] for choice in FIELD_TYPE_CHOICES}
    if field_type not in allowed_types:
        raise ValidationError(f"Unsupported field type '{field_type}'. Valid types: {', '.join(sorted(allowed_types))}")


def validate_input_data(module_name: str, data: Dict[str, Any], fields: List[Field], apply_defaults: bool = False) -> Dict[str, Any]:
    """
    Validate input data with strict parsing.
    All inputs arrive as strings and are parsed based on Field.type.
    Validates field existence, active status, and type constraints.
    Optionally applies default values for missing fields.
    """
    validated_data = {}
    field_map = {f.name: f for f in fields}

    # Check required fields
    for field in fields:
        if field.required and field.name not in data:
            raise ValidationError(f"Required field '{field.name}' is missing for module '{module_name}'", field.name)

    # Validate and parse each provided field
    for field_name, string_value in data.items():
        if field_name not in field_map:
            raise ValidationError(f"Unknown field '{field_name}' for module '{module_name}'", field_name)

        field = field_map[field_name]

        # Validate field is active
        if not field.is_active:
            raise ValidationError(f"Field '{field_name}' is not active for module '{module_name}'", field_name)

        # Parse string value based on field type with strict validation
        try:
            parsed_value = parse_string_value_by_field_type(string_value, field.type, field_name, metadata=getattr(field, 'metadata', None))
            validated_data[field_name] = parsed_value
        except (ValueError, TypeError) as e:
            raise ValidationError(
                f"Invalid value '{string_value}' for field '{field_name}' of type '{field.type}' in module '{module_name}': {str(e)}",
                field_name
            )

        # Additional validation for picklist fields
        if field.type in ['select', 'multiselect']:
            picklist_ids = parsed_value if field.type == 'multiselect' else [parsed_value]
            if picklist_ids:  # Only validate if there are IDs
                validate_picklist_ids(field, picklist_ids, module_name)

    # Apply default values for missing non-required fields if requested
    if apply_defaults:
        for field in fields:
            if field.name not in validated_data and not field.required and field.default_value:
                try:
                    # Parse the default value according to field type
                    default_parsed = parse_string_value_by_field_type(
                        field.default_value,
                        field.type,
                        field.name,
                        metadata=getattr(field, 'metadata', None)
                    )
                    validated_data[field.name] = default_parsed
                except (ValueError, TypeError) as e:
                    # Log warning but don't fail - invalid defaults shouldn't break record creation
                    # In production, this should be logged
                    pass

    return validated_data


def validate_record_input(module_name: str, data: Dict[str, Any], fields: List[Field], apply_defaults: bool = False) -> Dict[str, Any]:
    """
    Validate record input data - wrapper around validate_input_data for records.
    Ensures all data is properly validated and parsed.
    Optionally applies default values for missing fields.
    """
    return validate_input_data(module_name, data, fields, apply_defaults)


def parse_string_value_by_field_type(value: str, field_type: str, field_name: str, metadata: Dict[str, Any] = None) -> Any:
    """
    Parse string value based on field type with strict validation.
    All field types from FIELD_TYPE_CHOICES are supported.
    """
    if value is None or value == "":
        return None

    field_type = field_type.lower()
    metadata = metadata or {}

    # Text and textarea - accept as-is
    if field_type in ['text', 'textarea']:
        return str(value)

    # Number - parse as int
    elif field_type == 'number':
        try:
            # Only allow integers, no decimals
            val_str = str(value)
            if '.' in val_str or 'e' in val_str.lower():
                raise ValueError("Number fields only accept integers")
            return int(value)
        except ValueError:
            raise ValueError(f"'{value}' is not a valid integer")

    # Decimal, currency, percentage - parse as Decimal
    elif field_type in ['decimal', 'currency', 'percentage']:
        try:
            return Decimal(value)
        except:
            raise ValueError(f"'{value}' is not a valid decimal number")

    # Email - validate email format
    elif field_type == 'email':
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, value):
            raise ValueError(f"'{value}' is not a valid email address")
        return str(value)

    # Phone - digits only (configurable length)
    elif field_type == 'phone':
        # Remove all non-digit characters
        digits_only = re.sub(r'\D', '', value)
        if len(digits_only) < 10 or len(digits_only) > 15:
            raise ValueError(f"'{value}' is not a valid phone number (10-15 digits expected)")
        return digits_only

    # Boolean - strict true/false
    elif field_type == 'boolean':
        lower_value = value.lower().strip()
        if lower_value == 'true':
            return True
        elif lower_value == 'false':
            return False
        else:
            raise ValueError(f"'{value}' is not a valid boolean (must be 'true' or 'false')")

    # Date - parse YYYY-MM-DD
    elif field_type == 'date':
        try:
            parsed_date = datetime.strptime(value, '%Y-%m-%d').date()
            return parsed_date
        except ValueError:
            raise ValueError(f"'{value}' is not a valid date (expected format: YYYY-MM-DD)")

    # Time - parse HH:MM[:SS]
    elif field_type == 'time':
        try:
            # Try HH:MM:SS first, then HH:MM
            for fmt in ['%H:%M:%S', '%H:%M']:
                try:
                    parsed_time = datetime.strptime(value, fmt).time()
                    return parsed_time
                except ValueError:
                    continue
            raise ValueError(f"Could not parse time with any expected format")
        except:
            raise ValueError(f"'{value}' is not a valid time (expected formats: HH:MM or HH:MM:SS)")

    # Datetime - parse ISO-8601
    elif field_type == 'datetime':
        try:
            # Try various ISO-8601 formats
            formats = [
                '%Y-%m-%dT%H:%M:%S.%fZ',  # 2023-01-01T12:00:00.000Z
                '%Y-%m-%dT%H:%M:%SZ',     # 2023-01-01T12:00:00Z
                '%Y-%m-%dT%H:%M:%S.%f',   # 2023-01-01T12:00:00.000
                '%Y-%m-%dT%H:%M:%S',      # 2023-01-01T12:00:00
                '%Y-%m-%d %H:%M:%S.%f',   # 2023-01-01 12:00:00.000
                '%Y-%m-%d %H:%M:%S',      # 2023-01-01 12:00:00
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
            raise ValueError(f"No valid datetime format found")
        except:
            raise ValueError(f"'{value}' is not a valid datetime (expected ISO-8601 format)")

    # URL - validate URL format
    elif field_type == 'url':
        url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        if not re.match(url_pattern, value):
            raise ValueError(f"'{value}' is not a valid URL")
        return str(value)

    # Select - single picklist ID
    elif field_type == 'select':
        # For select fields, value should be a picklist ID
        # Validation of the ID existence happens separately
        return str(value)

    # Multiselect - semicolon-separated picklist IDs
    elif field_type == 'multiselect':
        # For multiselect fields, value can be:
        # 1. Comma-separated string of picklist IDs: "id1,id2,id3"
        # 2. List of picklist IDs: ["id1", "id2", "id3"]
        if isinstance(value, str):
            # Split by comma and clean up
            picklist_ids = [pid.strip() for pid in value.split(',') if pid.strip()]
            return picklist_ids
        elif isinstance(value, list):
            # Already a list, validate each item is string
            return [str(pid) for pid in value]
        else:
            raise ValueError(f"Multiselect value must be a string or list, got {type(value)}")

    # Lookup/Related Records - validate ID format (don't join tables)
    elif field_type in ['lookup', 'related_records']:
        # Basic UUID format validation (you can adjust this pattern)
        id_pattern = r'^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$'
        if not re.match(id_pattern, value, re.IGNORECASE):
            raise ValueError(f"'{value}' is not a valid record ID format")
        return str(value)

    # Formula - NOT accepted from API
    elif field_type == 'formula':
        # This branch might not be reached if we filter fields before calling this, 
        # but if we are here, it means the user tried to set a formula field.
        # "Formula fields MUST NOT be accepted in record create/update input"
        # Since this function `parse_string_value_by_field_type` is called for every field in input data
        # validation loop, raising ValueError here works, but `validate_input_data` wraps it.
        # However, `validate_input_data` iterates over `data.items()`.
        # If we raise here, it will be caught and wrapped as "Invalid value ...".
        # We want a clear "Cannot write to formula field" error? 
        # Actually proper place is in validate_input_data loop. 
        # usage: parse_string_value_by_field_type is called inside validate_input_data
        raise ValueError("Formula fields cannot be set via API - they are computed automatically")

    # File/Image - validate as reference ID or path
    elif field_type in ['file', 'image']:
        # Basic validation - should be a non-empty string (actual validation handled by storage layer)
        if not value or len(value.strip()) == 0:
            raise ValueError("File/image reference cannot be empty")
        return str(value)

    else:
        # Unknown field type - this should have been caught during field creation
        raise ValueError(f"Unsupported field type: {field_type}")



def validate_picklist_field_type(field: Field) -> None:
    """Validate that a field supports picklists (select or multiselect)"""
    if field.type not in ['select', 'multiselect']:
        raise ValidationError(
            f"Field '{field.name}' of type '{field.type}' does not support picklists. Only 'select' and 'multiselect' fields support picklists.",
            field.name
        )


def validate_picklist_ids(field: Field, picklist_ids: List[str], module_name: str) -> List[str]:
    """
    Validate picklist IDs for a field.
    Returns the validated IDs, raises exception if any are invalid.
    """
    # Validate field type
    validate_picklist_field_type(field)

    if not picklist_ids:
        return []

    # Get repository
    session: Session = container.resolve(Session)
    from .repository import CrudRepository
    repository = CrudRepository(session)

    # Get picklists by IDs for this field
    picklists = repository.get_picklists_by_ids(field.id, picklist_ids)

    # Check if all requested IDs were found
    found_ids = {p.id for p in picklists}
    invalid_ids = [pid for pid in picklist_ids if pid not in found_ids]

    if invalid_ids:
        raise InvalidPicklistValue(invalid_ids, field.name, module_name)

    # Additional validation: ensure picklists belong to the same module
    for picklist in picklists:
        if picklist.module_id != field.module_id:
            raise PicklistFieldMismatch(
                picklist.id,
                field.id,
                picklist.field_id
            )

    return picklist_ids


def validate_picklist_belongs_to_field(picklist_obj: PickList, field_id: str, module_id: str = None) -> None:
    """Validate that a picklist belongs to the specified field and optionally module"""
    if picklist_obj.field_id != field_id:
        raise PicklistFieldMismatch(picklist_obj.id, field_id, picklist_obj.field_id)

    if module_id is not None and picklist_obj.module_id != module_id:
        from .exceptions import ValidationError
        raise ValidationError(
            f"Picklist '{picklist_obj.id}' belongs to module '{picklist_obj.module_id}', expected '{module_id}'"
        )


class FormulaValidator:
    """Validator and parser for Formula expressions"""
    
    SUPPORTED_OPS = {'ADD', 'SUB', 'MUL', 'DIV'}
    # Pattern: OP(arg1, arg2)
    # Args can be: 
    # - Numeric literal: 10, 10.5
    # - Field reference: module.field 
    # - UUID (for stored formulas): aaaaaaaa-bbbb-...
    REGEX = re.compile(r'^([A-Z]{3})\s*\(([^,]+),\s*([^)]+)\)$')

    @classmethod
    def parse_and_validate(cls, expression: str, current_module_id: str) -> str:
        """
        Parse formula expression, validate references, and return normalized expression with UUIDs.
        Format: OP(arg1, arg2)
        """
        match = cls.REGEX.match(expression.strip())
        if not match:
            raise ValidationError(f"Invalid formula format. Expected 'OP(arg1, arg2)', got '{expression}'")

        op, arg1, arg2 = match.groups()
        
        if op not in cls.SUPPORTED_OPS:
            raise ValidationError(f"Unsupported operation '{op}'. Supported: {', '.join(cls.SUPPORTED_OPS)}")

        # Helper to resolve argument
        def resolve_arg(arg: str) -> str:
            arg = arg.strip()
            
            # 1. Check if numeric literal
            try:
                float(arg)
                return arg
            except ValueError:
                pass
                
            # 2. Check if UUID (already normalized)
            # Simple check for now, ideally strict UUID regex
            if len(arg) == 36 and '-' in arg: 
                 return arg

            # 3. Assume Module.Field reference
            parts = arg.split('.')
            if len(parts) != 2:
                raise ValidationError(f"Invalid reference '{arg}'. Expected 'Module.Field' or numeric literal.")
            
            mod_name, fld_name = parts
            
            # Resolve via Repository
            session: Session = container.resolve(Session)

            repo = CrudRepository(session)
            
            try:
                module = repo.get_module_by_name(mod_name)
            except ModuleNotFound:
                raise ValidationError(f"Referenced module '{mod_name}' not found")
                
            # Enforce same module for now? User requirements said "referenced field belongs to same module"
            if module.id != current_module_id:
                raise ValidationError(f"Cross-module formulas not supported yet. Field '{arg}' must belong to current module.")

            fields = repo.get_fields_for_module(module.id)
            field = next((f for f in fields if f.name == fld_name), None)
            
            if not field:
                raise ValidationError(f"Field '{fld_name}' not found in module '{mod_name}'")
                
            if field.type == 'formula':
                raise ValidationError(f"Cannot reference formula field '{arg}' (nested formulas not supported yet)")
                
            return field.id

        norm_arg1 = resolve_arg(arg1)
        norm_arg2 = resolve_arg(arg2)
        
        return f"{op}({norm_arg1}, {norm_arg2})"

