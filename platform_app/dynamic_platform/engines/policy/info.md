# Policy Engine — How to Use and How to Code

The policy engine provides **DB-backed authorization**: it evaluates **intents** (action + resource + optional module/record/field) against stored rules and returns a **PolicyDecision** (allow/deny, optional record_filter and field-level controls). It is used **before** DB queries by CRUD engines; policy **configuration** (CRUD) is separate from **runtime evaluation**.

---

## 1. How to Use the Policy Engine

### 1.1 Bootstrap and context

Policy is registered in `bootstrap/local.py` before CRUD engines. Ensure `init_local()` has run and that **Context** is set with at least `user_id` and `roles` (and optionally `attributes` for attribute-based rules):

```python
from dynamic_platform.bootstrap.local import init_local
from dynamic_platform.core.context import Context

init_local()

Context.set(
    tenant_id="t1",
    user_id="user-123",
    roles=["admin", "sales"],
    schema_name="test",
    attributes={"department": "sales"},  # optional, for attribute-based policies
)
```

### 1.2 Resolve services

```python
from dynamic_platform.core.container import container
from dynamic_platform.core.interfaces.policy import (
    PolicyService as PolicyServiceInterface,
    PolicyAdminService as PolicyAdminServiceInterface,
)

policy_service = container.resolve(PolicyServiceInterface)   # runtime evaluation
policy_admin = container.resolve(PolicyAdminServiceInterface)  # CRUD for policy rules
```

### 1.3 Runtime evaluation (PolicyService)

Use **evaluate** when you need a permission decision (e.g. inside another engine before a DB operation):

```python
from dynamic_platform.core.types import (
    PolicyIntent,
    PolicyAction,
    PolicyResource,
    CoreResources,
)

intent = PolicyIntent(
    action=PolicyAction.READ,
    resource=CoreResources.RECORD,
    module_id="module-uuid",
    record_id="record-uuid",  # optional
)
decision = policy_service.evaluate(intent)

if not decision.allow:
    raise AuthorizationError("Access denied")

# If allow: use decision.record_filter in list/search queries;
# use decision.allowed_fields / decision.denied_fields for field masking.
```

**PolicyDecision** fields:

- **allow** (bool): `True` if at least one matching ALLOW and no matching DENY.
- **record_filter**: SQLAlchemy expression to AND with record queries (for resource `"record"`); `None` if not applicable.
- **allowed_fields** / **denied_fields**: sets of field names for read/write masking; apply in your service after loading data.

### 1.4 Admin CRUD (PolicyAdminService)

Create, update, delete, and list policy rules (no tenant_id in data; isolation is by schema):

```python
# Create
policy_id = policy_admin.create_policy({
    "name": "Sales read contacts",
    "description": "Sales role can read contact records",
    "module_id": "contacts-module-id",  # or None for global
    "effect": "allow",
    "action": "read",
    "resource": "record",
    "priority": 10,
    "is_active": True,
    "subjects": [
        {"subject_type": "role", "subject_key": "sales", "subject_value": None},
    ],
    "conditions": [
        {"lhs": "record.created_by", "operator": "=", "rhs_type": "context", "rhs_value": "user_id"},
    ],
    "field_permissions": [
        {"field_name": "salary", "permission": "deny"},
    ],
})

# Update
policy_admin.update_policy(policy_id, {"priority": 20, "is_active": False})

# List (pass "" or specific module_id)
policies = policy_admin.list_policies("")  # all
policies = policy_admin.list_policies("contacts-module-id")

# Delete
policy_admin.delete_policy(policy_id)
```

---

## 2. What You Need to Do (Checklist)

| Task | Where | Notes |
|------|--------|------|
| Set context before request | Transport / middleware | `user_id`, `roles` required; `attributes` optional for attribute-based rules |
| Evaluate before sensitive operations | CRUD (or other) engines | Call `policy_service.evaluate(intent)`; enforce `decision.allow`, `record_filter`, field sets |
| Enforce deny | Your service | Single-record: raise `AuthorizationError`; list: return empty; field: mask or reject |
| Admin authorization | Transport layer | Restrict who can call PolicyAdminService (e.g. admin-only); policy engine does not enforce this |
| Add new resources/actions | `core/types.py` (PolicyAction, PolicyResource), policy schema if needed | Keep effect/action/resource enums in sync with schema and compiler |
| Extend condition language | `compiler.py` | Add operators or lhs/rhs_type in compiler; keep structured only (no raw SQL) |

---

## 3. File Structure and Coding Standards

### 3.1 Directory layout

```
engines/policy/
├── schema.py         # Policy, PolicySubject, PolicyCondition, PolicyFieldPermission (on CRUD Base)
├── repository.py     # PolicyRepository (single class, no mixins)
├── compiler.py       # build_policy_condition_expression, build_policy_filter (conditions → SQLAlchemy)
├── service.py        # PolicyEngine (implements PolicyService + PolicyAdminService)
├── exceptions.py     # AuthorizationError, PolicyNotFound, PolicyException
├── __init__.py       # Re-exports for convenience
└── info.md           # This file
```

### 3.2 Schema (`schema.py`)

- Use **`Base`** from `engines/crud.schema` so policy tables are created with `Base.metadata.create_all(bind=engine)`.
- **No tenant_id**; tenant isolation is by database schema (search_path).
- **policy**: one row = one rule (effect, action, resource, priority, module_id nullable, is_active).
- **policy_subject**: who the rule applies to (role / user / attribute).
- **policy_condition**: structured only (lhs, operator, rhs_type, rhs_value); compiler turns these into SQLAlchemy.
- **policy_field_permission**: field_name + permission (read/write/deny).

```python
from dynamic_platform.engines.crud.schema import Base

class Policy(Base):
    __tablename__ = "policy"
    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), nullable=True)
    effect = Column(String(20), nullable=False)  # 'allow' | 'deny'
    action = Column(String(20), nullable=False)
    resource = Column(String(50), nullable=False)
    priority = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    # ... relationships to PolicySubject, PolicyCondition, PolicyFieldPermission
```

### 3.3 Repository (`repository.py`)

- **Single class** `PolicyRepository`; constructor takes `Session`.
- **get_candidate_policies(action, resource, module_id)**: load policies matching action/resource and (module_id IS NULL OR module_id = module_id), ordered by priority DESC; use `joinedload` for subjects, conditions, field_permissions.
- **get_policy_by_id**, **list_policies(module_id)** (None = all).
- **insert_policy** / **update_policy** / **delete_policy**: full CRUD for admin; handle child rows (subjects, conditions, field_permissions) in one transaction.
- No business logic (no “who can do what”); that lives in the service.

### 3.4 Compiler (`compiler.py`)

- **Structured conditions only**: no raw SQL; only build SQLAlchemy expressions from (lhs, operator, rhs_type, rhs_value).
- **build_policy_condition_expression(record_table, lhs, operator, rhs_type, rhs_value, context)**:
  - Resolve **rhs** from context (e.g. `rhs_type="context"`, `rhs_value="user_id"` → `context.user_id`).
  - Map **lhs** to a column (e.g. `record.created_by` or `record.owner_id` → Record.created_by).
  - Return a single SQLAlchemy binary expression (`col == value`, `col.in_(...)`, etc.) or `None` if invalid.
- **build_policy_filter(record_table, conditions, context)**: AND together all condition expressions for one policy.
- Use **Context** only for reading identity (user_id, roles, attributes); no tenant_id.

### 3.5 Service (`service.py`)

- **PolicyEngine** implements both **PolicyService** and **PolicyAdminService**.
- **Constructor**: `(session: Session, repository: PolicyRepository, record_table: Optional[Any] = None)`. `record_table` is the Record model used to build `record_filter` for resource `"record"`.
- **evaluate(intent)**:
  1. Get `Context.current()`.
  2. Load candidate policies via repository (action, resource, module_id).
  3. Filter policies by **subject match** (at least one subject: role in context.roles, or user_id match, or attribute match).
  4. Sort by priority DESC; **DENY overrides ALLOW** (any DENY → return deny decision).
  5. Combine ALLOW policies: **record_filter** = OR of each policy’s compiled conditions; **allowed_fields** / **denied_fields** = merge per spec (denied = union of denies; allowed = allow union minus denied).
  6. No matching policy → **implicit deny**.
- **create_policy** / **update_policy** / **delete_policy** / **list_policies**: validate and call repository; return domain-friendly data (e.g. list of dicts for list_policies).

### 3.6 Exceptions (`exceptions.py`)

- **PolicyException** (base).
- **AuthorizationError**: raised when access is denied (used by CRUD engines).
- **PolicyNotFound**: for admin operations when policy_id does not exist.

### 3.7 Bootstrap registration

In `bootstrap/local.py`:

- Register **PolicyRepository** (transient).
- Register **PolicyServiceInterface** with a **factory** that resolves `Session`, `PolicyRepository`, and passes `Record` (from crud.schema) as `record_table` for PolicyEngine.
- Register **PolicyAdminServiceInterface** with a factory that returns `container.resolve(PolicyServiceInterface)` so both resolve to the same PolicyEngine instance.
- Policy tables are created because **policy schema is imported** before `Base.metadata.create_all(bind=engine)`.

---

## 4. Semantics (Quick Reference)

- **Matching**: policy applies if `is_active`, action/resource/module_id match, and at least one subject matches context (role/user/attribute).
- **Combination**: sort by priority DESC; first DENY → deny; else if any ALLOW → allow and merge record_filter (OR) and field permissions.
- **record_filter**: only from ALLOW policies; combined with OR; applied to list/search in RecordCrudEngine.
- **Field permissions**: denied_fields = union of deny rules; allowed_fields = union of allow rules minus denied_fields; default deny if unspecified.

---

## 5. Dependencies

- **core**: `Context`, `PolicyIntent`, `PolicyDecision`, `PolicyAction`, `PolicyResource`, `CoreResources`; interfaces in `core.interfaces.policy`.
- **CRUD**: `Record` (and its table) passed into PolicyEngine for building record_filter; policy schema uses CRUD `Base`.
- **No tenant_id** in policy models or evaluation logic.

Use **constructor injection** only; no globals. Keep the engine **framework-agnostic** and testable by mocking the repository and context.
