# CRUD Engine — How to Use and How to Code

The CRUD engine provides **dynamic modules, fields, records, picklists, layouts, and formulas**: a metadata-driven data model (Salesforce-like) with validation, mapping, and policy integration.

---

## 1. How to Use the CRUD Engine

### 1.1 Bootstrap and context

Ensure the app has run the composition root and that request context is set:

```python
from dynamic_platform.bootstrap.local import init_local
from dynamic_platform.core.context import Context

init_local()

# Per request (e.g. in middleware or transport):
Context.set(
    tenant_id="tenant-1",
    user_id="user-123",
    roles=["admin", "user"],
    request_id="req-456",
    schema_name="test",
)
```

### 1.2 Resolve services from the container

Resolve by **interface**, not implementation:

```python
from dynamic_platform.core.container import container
from dynamic_platform.core.interfaces.crud import (
    RecordInterface,
    ModuleInterface,
    FieldInterface,
    PicklistInterface,
    LayoutInterface,
)

record_service = container.resolve(RecordInterface)
module_service = container.resolve(ModuleInterface)
field_service = container.resolve(FieldInterface)
picklist_service = container.resolve(PicklistInterface)
layout_service = container.resolve(LayoutInterface)
```

### 1.3 Typical flows

**Create a module and add fields:**

```python
# Create module
module = module_service.create_module("Contacts", description="Contact records")

# Create layout (optional; some flows use default layout)
layout = layout_service.create_layout(module.name, "Default", description="Default layout")

# Create fields
field_service.create_field(
    module.name, layout.id, "Email", "email", required=True
)
field_service.create_field(
    module.name, layout.id, "Status", "select",
    metadata={"options": [{"label": "Active", "value": "active"}]}
)
```

**Create and read a record:**

```python
record = record_service.create("Contacts", {"Email": "a@b.com", "Status": "active"})
one = record_service.read("Contacts", record.id)
records = record_service.list("Contacts", page=1, page_size=10)
```

**Picklists (for select/multiselect fields):**

```python
picklist_service.create_picklist(module_name, field_name, {"value": "opt1", "display_order": 0})
```

All of the above are subject to **policy** (Record/Field/Module); denied operations raise `AuthorizationError` or return empty list where applicable.

---

## 2. What You Need to Do (Checklist)

| Task | Where | Notes |
|------|--------|------|
| Set context before request | Transport / middleware | `Context.set(tenant_id=..., user_id=..., roles=..., schema_name=...)` |
| Resolve by interface | Your code / handlers | Use `RecordInterface`, `ModuleInterface`, etc., not concrete classes |
| Handle engine exceptions | Transport / API layer | Catch `ModuleNotFound`, `ValidationError`, `RecordNotFound`, `AuthorizationError`, etc. |
| Add new field types | `schema.py` (`FIELD_TYPE_CHOICES`), `validators.py`, `mappers.py` | Extend validation and mapping for the new type |
| Add new domain (e.g. new entity) | New interface in `core/interfaces/crud.py`, new mixin in `repository/`, new service in `service/SqlAlchemyService/` | Follow existing pattern; register in `bootstrap/local.py` |
| Add policy for new operations | Policy engine + this engine | Call `PolicyService.evaluate(intent)` before DB in the service method |

---

## 3. File Structure and Coding Standards

### 3.1 Directory layout

```
engines/crud/
├── schema.py              # SQLAlchemy models (Module, Field, Record, Layout, PickList, Formula, RelatedRecord)
├── exceptions.py          # CrudException, ModuleNotFound, ValidationError, RecordNotFound, etc.
├── validators.py          # validate_module_exists, validate_record_input, validate_field_type_*, etc.
├── mappers.py             # map_fields_to_columns, map_columns_to_data (field name ↔ column name)
├── events.py              # RECORD_CREATED, RECORD_UPDATED, RECORD_DELETED
├── hooks.py               # Lifecycle hooks (before_create, after_create) — optional
├── repository/
│   ├── __init__.py        # CrudRepository = mixin composition
│   ├── modules.py         # ModuleRepositoryMixin
│   ├── fields.py          # FieldRepositoryMixin
│   ├── records.py         # RecordRepositoryMixin
│   ├── picklists.py       # PicklistRepositoryMixin
│   ├── layouts.py         # LayoutRepositoryMixin
│   └── formulas.py       # FormulaRepositoryMixin
├── service/
│   ├── __init__.py        # Re-exports all *CrudEngine and PicklistService
│   └── SqlAlchemyService/
│       ├── __init__.py    # Re-exports ModuleCrudEngine, FieldCrudEngine, RecordCrudEngine, etc.
│       ├── modules.py     # ModuleCrudEngine
│       ├── fields.py      # FieldCrudEngine
│       ├── records.py     # RecordCrudEngine
│       ├── picklists.py   # PicklistService
│       ├── layouts.py    # LayoutCrudEngine
│       └── formulas.py   # FormulaCrudEngine
└── info.md                # This file
```

### 3.2 Schema (`schema.py`)

- Use the single **`Base`** from this file; all CRUD tables share it so `Base.metadata.create_all(bind=engine)` creates them.
- Use **audit columns** where applicable: `created_at`, `updated_at`, `created_by`, `updated_by`.
- **Relationships**: use `relationship()` and `back_populates` for clarity.
- **Constants**: e.g. `FIELD_TYPE_CHOICES`, `MAX_COLUMNS`; keep in one place.

```python
# Example pattern
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

Base = declarative_base()

class Module(Base):
    __tablename__ = "modules"
    id = Column(String(50), primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    # ... audit columns
    fields = relationship("Field", back_populates="module_rel")
```

### 3.3 Repository (mixins)

- **One file per domain** (e.g. `records.py`, `modules.py`); each defines a **Mixin** class with methods that take `self.session` (and optionally other mixins for cross-domain helpers).
- **`CrudRepository`** in `repository/__init__.py` composes all mixins and accepts `Session` in `__init__`.
- Methods do **only data access**: build queries, execute, return ORM objects or simple structures. No business rules, no policy.
- Use **SQLAlchemy 2.x** style: `select()`, `and_()`, `update()`, `delete()`; avoid legacy `session.query()` where you can for new code.
- **Pagination**: support `limit`/`offset` or `page`/`page_size` as appropriate.

```python
# repository/records.py — mixin pattern
from sqlalchemy import select, and_
from ..schema import Record

class RecordRepositoryMixin:
    def __init__(self, session: Session):
        self.session = session

    def get_record(self, module_id: str, record_id: str) -> Record:
        stmt = select(Record).where(
            and_(Record.module_id == module_id, Record.id == record_id)
        )
        return self.session.execute(stmt).scalar_one_or_none()
```

### 3.4 Validators (`validators.py`)

- **Pure functions** that take inputs and either return validated/normalized values or **raise** engine exceptions (`ValidationError`, `ModuleNotFound`, etc.).
- Used **inside the service layer** before calling the repository.
- Keep validators **stateless**; pass in any needed data (e.g. list of modules, list of fields).

```python
def validate_module_exists(module_name: str, modules: List[Module]) -> Module:
    module_map = {m.name: m for m in modules}
    if module_name not in module_map:
        raise ModuleNotFound(module_name)
    return module_map[module_name]
```

### 3.5 Mappers (`mappers.py`)

- Convert between **domain/API shape** (e.g. `{field_name: value}`) and **persistence shape** (e.g. `{column_1: "...", column_2: "..."}`).
- Use **field definitions** (e.g. `Field.column_name`, `Field.type`) so one place controls the mapping.
- Used by the service after validation and before/after repository calls.

### 3.6 Service layer (`service/SqlAlchemyService/<domain>.py`)

- **One class per interface** (e.g. `RecordCrudEngine` implements `RecordInterface`).
- **Constructor**: accept only what you need, with **type hints** so the container can resolve (e.g. `Session`, `CrudRepository`, `PolicyServiceInterface`).
- **Per-method flow** (typical):
  1. Get `Context.current()` if you need user/tenant/roles.
  2. **Policy** (if applicable): build `PolicyIntent`, call `policy_service.evaluate(intent)`; if not allowed, raise `AuthorizationError` or return empty.
  3. **Validate**: call validators; resolve module/field by name/id as needed.
  4. **Map** input to persistence shape (mappers).
  5. **Repository**: call repository methods (create/read/update/delete/list).
  6. **Map** persistence back to domain (e.g. `Record` with `data` dict).
  7. Optionally publish **events** (e.g. `RECORD_CREATED`).
  8. Return **domain objects** (e.g. `Record`), not ORM instances.

```python
# service/SqlAlchemyService/records.py — pattern
class RecordCrudEngine(RecordInterface):
    def __init__(self, session: Session, repository: CrudRepository, policy_service: PolicyServiceInterface):
        self.session = session
        self.repository = repository
        self.policy_service = policy_service

    def create(self, module: str, data: Dict[str, Any]) -> Record:
        ctx = Context.current()
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)
        self._evaluate_record_policy(PolicyAction.CREATE, module_obj.id)
        fields = self.repository.get_fields_for_module(module_obj.id)
        validated_data = validate_record_input(module, data, fields, apply_defaults=True)
        column_data = map_fields_to_columns(validated_data, fields)
        record_orm = self.repository.insert_record(module_obj.id, column_data, ctx.user_id)
        return _to_domain_record(record_orm, module, validated_data)
```

### 3.7 Exceptions (`exceptions.py`)

- Base: **`CrudException`**.
- Subclass per error type: `ModuleNotFound`, `ValidationError`, `RecordNotFound`, `AuthorizationError` (from policy), etc.
- Include **context** in the message (e.g. module name, record id).

### 3.8 Bootstrap registration

In `bootstrap/local.py`:

- Register **Session** (transient) and **CrudRepository** (transient).
- Register each **interface → implementation** (singleton): e.g. `RecordInterface` → `RecordCrudEngine`. The container will inject `Session`, `CrudRepository`, and `PolicyServiceInterface` by type.
- Call **`Base.metadata.create_all(bind=engine)`** after all models are imported (policy schema is imported so its tables are on the same `Base`).

---

## 4. Adding a New Domain (e.g. “Tags”)

1. **Interface** in `core/interfaces/crud.py`: e.g. `TagInterface` with `create_tag`, `list_tags`, ...
2. **Schema** in `engines/crud/schema.py`: e.g. `Tag(Base)` and relations if needed.
3. **Repository mixin** in `engines/crud/repository/tags.py`: e.g. `TagRepositoryMixin` with `insert_tag`, `list_tags`, ...
4. **Compose** in `repository/__init__.py`: add `TagRepositoryMixin` to `CrudRepository`.
5. **Service** in `service/SqlAlchemyService/tags.py`: e.g. `TagCrudEngine(TagInterface)` with constructor `(Session, CrudRepository)` and methods that validate → repository → domain.
6. **Re-export** in `service/SqlAlchemyService/__init__.py`: add `TagCrudEngine` to imports and `__all__`.
7. **Bootstrap**: `container.register(TagInterface, TagCrudEngine, scope=Scope.SINGLETON)`.

---

## 5. Dependencies

- **core**: `Context`, `container`, `types.Record`, interfaces in `core.interfaces.crud`, policy interfaces and types when doing checks.
- **Policy engine**: `PolicyService.evaluate()` and `AuthorizationError`; policy is invoked inside CRUD services before DB access.
- **Providers**: `SessionLocal`, `engine` from `providers.database` (used in bootstrap).

Use **relative imports** within the engine (e.g. `from ...repository import CrudRepository`) and **absolute** for core (e.g. `from dynamic_platform.core.context import Context`) where it avoids circular imports.
