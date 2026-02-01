# engines/crud/mappers.py
from typing import Dict, Any, List
from .schema import Field, Record
from .validators import parse_string_value_by_field_type, validate_input_data
from .exceptions import ColumnLimitExceeded
from .exceptions import ColumnLimitExceeded
from ...core.container import container
from sqlalchemy.orm import Session


def map_fields_to_columns(validated_data: Dict[str, Any], fields: List[Field]) -> Dict[str, Any]:
    """
    Convert validated input {field_name: parsed_value} into {column_n: string_value}
    using Field.column_name mapping. Values are already validated and parsed.
    """
    column_data = {}
    field_map = {field.name: field for field in fields}

    for field_name, parsed_value in validated_data.items():
        if field_name in field_map:
            field = field_map[field_name]
            column_name = field.column_name

            # Handle picklist fields specially
            if field.type == 'select':
                # Single picklist ID as string
                column_data[column_name] = str(parsed_value) if parsed_value is not None else None
            elif field.type == 'multiselect':
                # List of picklist IDs - join with semicolon
                if isinstance(parsed_value, list):
                    column_data[column_name] = ';'.join(str(pid) for pid in parsed_value) if parsed_value else None
                else:
                    column_data[column_name] = str(parsed_value) if parsed_value is not None else None
            else:
                # Store as string for TEXT columns
                column_data[column_name] = str(parsed_value) if parsed_value is not None else None
        else:
            # This should never happen as validation already checked field existence
            raise ValueError(f"Unknown field '{field_name}'")

    return column_data


def map_data_to_columns(validated_data: Dict[str, Any], fields: List[Field]) -> Dict[str, Any]:
    """Map validated field names to column names for storage"""
    column_data = {}
    field_map = {field.name: field for field in fields}

    for field_name, parsed_value in validated_data.items():
        if field_name in field_map:
            field = field_map[field_name]
            column_name = field.column_name
            # Convert parsed value to string for storage in TEXT columns
            column_data[column_name] = str(parsed_value) if parsed_value is not None else None
        else:
            # This should never happen as validation already checked field existence
            raise ValueError(f"Unknown field '{field_name}'")

    return column_data


def map_columns_to_data(record: Record, fields: List[Field]) -> Dict[str, Any]:
    """Map column values back to field names for retrieval"""
    data = {}
    column_to_field = {field.column_name: field for field in fields}

    for column_name, field in column_to_field.items():
        value = getattr(record, column_name)
        if value is not None:
            # Handle picklist fields specially
            if field.type in ['select', 'multiselect']:
                data[field.name] = expand_picklist_values(value, field)
            else:
                # Basic type conversion based on field type
                data[field.name] = convert_column_value(value, field.type, field.name)

    return data


def expand_picklist_values(stored_value: str, field: Field) -> List[Dict[str, Any]]:
    """
    Expand stored picklist IDs into full picklist objects.
    stored_value is semicolon-separated IDs like "id1;id2;id3"
    Returns list of {"id": "...", "value": "..."} objects
    """


    if not stored_value or stored_value.strip() == "":
        return []

    # Split by semicolon and clean up
    picklist_ids = [pid.strip() for pid in stored_value.split(';') if pid.strip()]

    if not picklist_ids:
        return []

    # Get repository
    session: Session = container.resolve(Session)
    from .repository import CrudRepository
    repository = CrudRepository(session)

    # Get picklist objects
    picklists = repository.get_picklists_by_ids(field.id, picklist_ids)

    # Convert to dict format
    result = []
    picklist_map = {p.id: p for p in picklists}

    for pid in picklist_ids:
        if pid in picklist_map:
            picklist_obj = picklist_map[pid]
            result.append({
                "id": picklist_obj.id,
                "value": picklist_obj.value
            })

    return result


def convert_column_value(value: str, field_type: str, field_name: str = "unknown") -> Any:
    """
    Convert string column value back to appropriate type.
    Uses the same strict parsing logic as input validation.
    """

    if value is None or value == "":
        return None

    try:
        return parse_string_value_by_field_type(value, field_type, field_name)
    except (ValueError, TypeError):
        # If parsing fails during retrieval, return the raw string value
        # This prevents crashes but maintains data integrity
        return value


def assign_column_to_field(module_name: str, existing_fields: List[Field]) -> str:
    """
    Assign the next available column to a new field.
    Checks existing fields and assigns column_(n+1).
    Raises ColumnLimitExceeded if limit exceeded.
    """
    # Extract used column numbers
    used_columns = set()
    for field in existing_fields:
        if field.column_name and field.column_name.startswith('column_'):
            try:
                col_num = int(field.column_name[7:])  # Remove 'column_' prefix
                used_columns.add(col_num)
            except ValueError:
                continue

    # Find the next available column
    max_columns = 50
    for i in range(1, max_columns + 1):
        if i not in used_columns:
            return f"column_{i}"

    # If we get here, all columns are used
    raise ColumnLimitExceeded(module_name)