"""
PolicyCompiler: converts policy_condition rows into SQLAlchemy expressions.
Structured constraints only; no raw SQL.
"""
from typing import Any, List, Optional

from sqlalchemy import ColumnElement, and_

from dynamic_platform.core.context import Context

# LHS "record.xxx" maps to Record model attribute. Alias for owner_id -> created_by.
RECORD_LHS_ALIASES = {"owner_id": "created_by"}


def _resolve_rhs_value(
    rhs_type: str,
    rhs_value: Optional[str],
    context: Context,
) -> Any:
    if rhs_type == "literal":
        return rhs_value
    if rhs_type == "context":
        if rhs_value == "user_id":
            return context.user_id
        if rhs_value == "roles":
            return context.roles
        if getattr(context, "attributes", None) and rhs_value:
            return context.attributes.get(rhs_value)
        return None
    if rhs_type == "record":
        # For "record" we would need the actual record value; not available at filter build time.
        # Used when combining two record columns; caller can pass a bound value later if needed.
        return rhs_value
    return rhs_value


def build_policy_condition_expression(
    record_table: Any,
    lhs: str,
    operator: str,
    rhs_type: str,
    rhs_value: Optional[str],
    context: Context,
) -> Optional[ColumnElement]:
    """
    Build a single SQLAlchemy expression for one policy condition.
    lhs: e.g. "record.created_by", "record.owner_id"
    operator: '=', '!=', 'IN', 'NOT_IN', '>', '<'
    rhs_type: 'literal', 'context', 'record'
    Returns None if the condition cannot be compiled (e.g. unknown column).
    """
    if not lhs.startswith("record."):
        return None
    attr_name = lhs[7:].strip()
    attr_name = RECORD_LHS_ALIASES.get(attr_name, attr_name)
    col = getattr(record_table, attr_name, None)
    if col is None:
        return None
    value = _resolve_rhs_value(rhs_type, rhs_value, context)
    if value is None and rhs_type != "literal":
        return None

    op = (operator or "").strip().upper()
    if op == "=":
        return col == value
    if op == "!=":
        return col != value
    if op == ">":
        return col > value
    if op == "<":
        return col < value
    if op == "IN":
        if isinstance(value, list):
            return col.in_(value)
        return col == value
    if op == "NOT_IN":
        if isinstance(value, list):
            return col.notin_(value)
        return col != value
    return None


def build_policy_filter(
    record_table: Any,
    conditions: List[Any],
    context: Context,
) -> Optional[ColumnElement]:
    """
    Combine all conditions for one policy with AND.
    Each condition has: lhs, operator, rhs_type, rhs_value.
    """
    if not conditions:
        return None
    parts = []
    for c in conditions:
        expr = build_policy_condition_expression(
            record_table,
            c.lhs,
            c.operator,
            c.rhs_type,
            c.rhs_value,
            context,
        )
        if expr is not None:
            parts.append(expr)
    if not parts:
        return None
    return and_(*parts)
