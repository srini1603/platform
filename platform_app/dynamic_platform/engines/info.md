# Engines — Overview and Standards

This directory contains **platform engines**: self-contained business-logic layers that implement **interfaces** defined in `core/interfaces/`. Each engine follows the same architectural pattern for consistency and testability.

---

## Standard Engine Pattern

Every engine should align with **Clean Architecture** and platform conventions:

```
core/interfaces/<name>.py     →  Contract (ABC)
         ↓
engines/<engine>/
  schema.py                    →  Data model (SQLAlchemy, if DB-backed)
  repository.py or repository/ →  Data access (load/save, no business rules)
  validators.py (optional)     →  Input validation
  mappers.py (optional)        →  Domain ↔ persistence mapping
  events.py (optional)         →  Event constants
  exceptions.py                →  Engine-specific exceptions
  service/                     →  One or more service classes implementing interfaces
    __init__.py                →  Re-exports all services
    <domain>.py                →  One service class per domain/interface
  info.md                      →  This file’s sibling: how to use this engine
         ↓
bootstrap/local.py             →  Register interfaces → implementations + create tables
```

### What You Must Do for a New Engine

1. **Define the contract** in `core/interfaces/<name>.py`: abstract methods, type hints, docstrings.
2. **Add domain types** in `core/types.py` if the engine introduces new DTOs (e.g. `PolicyIntent`, `PolicyDecision`).
3. **Implement schema** (if DB): one file using `Base` from `engines/crud/schema` (or a shared base) so `Base.metadata.create_all()` creates tables.
4. **Implement repository**: data access only (queries, insert/update/delete). No business rules.
5. **Implement service(s)**: one class per interface; constructor-injected dependencies (e.g. `Session`, repository); orchestrate validation → repository → domain objects → events.
6. **Register in bootstrap**: register repository (usually `Scope.TRANSIENT`), then interface → implementation (usually `Scope.SINGLETON`). If the implementation needs a factory (e.g. extra constructor args), use `factory=...`.
7. **Add an `info.md`** under `engines/<engine>/` describing how to use the engine, what to implement, and coding conventions (see CRUD and Policy `info.md` for templates).

### Coding Standards (All Engines)

- **Python 3.12+**, **type hints** on all public methods and parameters.
- **PEP 8** + **Black** (120 chars) + **isort**.
- **Naming**: `PascalCase` for classes and interfaces; `snake_case` for functions, methods, variables; `UPPER_CASE` for constants; interfaces end with `Interface` (e.g. `RecordInterface`).
- **Constructor injection only**: no globals; dependencies passed in and resolved by the container.
- **Docstrings** for every public method; brief inline comments for non-obvious logic.
- **Exceptions**: engine-specific exceptions in `engines/<engine>/exceptions.py`; use clear, context-rich messages.
- **Context**: use `Context.current()` for request-scoped data (e.g. `user_id`, `roles`); do not add tenant_id to engine logic when isolation is by schema.

---

## Engines in This Repo

| Engine   | Path           | Interfaces                    | Purpose                                      |
|----------|----------------|-------------------------------|----------------------------------------------|
| **CRUD** | `engines/crud/`| Record, Module, Field, Picklist, Layout, (Formula) | Dynamic modules, fields, records, picklists, layouts. |
| **Policy** | `engines/policy/` | PolicyService, PolicyAdminService | Authorization: evaluate intents, admin CRUD for policy rules. |

See each engine’s **info.md** for:

- How to **use** the engine (resolve from container, call methods).
- What **you need to do** (implement, extend, or integrate).
- **How to code** (file layout, patterns, examples).

---

## Quick Reference: Using Any Engine

```python
from dynamic_platform.bootstrap.local import init_local
from dynamic_platform.core.container import container

init_local()  # Wire DI and create tables

# Resolve by interface (see engine’s info.md for the right interface)
service = container.resolve(SomeInterface)
result = service.some_method(...)
```

Always set **Context** before handling a request (e.g. in transport or middleware):

```python
from dynamic_platform.core.context import Context

Context.set(
    tenant_id="...",
    user_id="...",
    roles=["admin"],
    request_id="...",
    schema_name="test",  # or tenant schema
)
```
