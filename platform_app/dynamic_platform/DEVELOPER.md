# Developer Documentation

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Design Patterns](#design-patterns)
3. [Coding Standards](#coding-standards)
4. [Project Structure](#project-structure)
5. [Key Components](#key-components)
6. [Dependency Injection](#dependency-injection)
7. [Database Layer](#database-layer)
8. [Service Layer](#service-layer)
9. [Interface-Driven Development](#interface-driven-development)
10. [Event-Driven Architecture](#event-driven-architecture)
11. [Context Management](#context-management)
12. [Error Handling](#error-handling)
13. [Testing Strategy](#testing-strategy)
14. [Development Workflow](#development-workflow)
15. [Deployment Guidelines](#deployment-guidelines)

## Architecture Overview

This platform implements a **Clean Architecture** with clear separation of concerns, organized into concentric layers:

```
┌─────────────────────────────────────┐
│         Transport Layer             │
│    (HTTP/gRPC/CLI Handlers)         │
└─────────────────────────────────────┘
                    │
┌─────────────────────────────────────┐
│         Context Layer               │
│    (Tenant/User/Request Context)    │
└─────────────────────────────────────┘
                    │
┌─────────────────────────────────────┐
│       Service Interfaces            │
│    (CRUD/Module/Field Contracts)    │
└─────────────────────────────────────┘
                    │
┌─────────────────────────────────────┐
│         Engine Layer                │
│    (Business Logic Implementation)  │
└─────────────────────────────────────┘
                    │
┌─────────────────────────────────────┐
│        Repository Layer             │
│    (Data Access & Persistence)      │
└─────────────────────────────────────┘
                    │
┌─────────────────────────────────────┐
│       Infrastructure Layer          │
│    (Database/Events/External APIs)  │
└─────────────────────────────────────┘
```

### Layer Responsibilities

- **Transport Layer**: HTTP handlers, API endpoints, request/response serialization
- **Context Layer**: Thread-safe request context, tenant/user isolation
- **Service Layer**: Business logic, validation, orchestration
- **Repository Layer**: Data access patterns, query building, persistence
- **Infrastructure Layer**: Database connections, external services, messaging

## Design Patterns

### 1. Dependency Injection (DI)
- **Container-based DI** using `core/container.py`
- **Interface binding** for loose coupling
- **Singleton services** for shared state
- **Factory pattern** for complex object creation

```python
# Registration
container.register(RecordInterface, RecordCrudEngine)

# Resolution
service = container.resolve(RecordInterface)
```

### 2. Repository Pattern
- **Abstracts data access** from business logic
- **Query building** with SQLAlchemy
- **Transaction management** with context managers
- **Domain object mapping** between ORM and business models

### 3. Service Layer Pattern
- **Orchestrates business operations**
- **Coordinates multiple repositories**
- **Handles cross-cutting concerns** (validation, events, permissions)
- **Returns domain objects** (not ORM entities)

### 4. Interface Segregation
- **Small, focused interfaces** (RecordInterface, ModuleInterface, FieldInterface)
- **Single responsibility** per interface
- **Easy to mock and test**
- **Clear contracts** between layers

### 5. Event-Driven Architecture
- **Domain events** for loose coupling
- **Asynchronous processing** with EventBus
- **Audit trail** through event logging
- **Workflow triggers** based on events

### 6. Context Object Pattern
- **Thread-safe context** storage
- **Request-scoped data** (tenant, user, roles)
- **Automatic cleanup** after request completion

## Coding Standards

### Python Standards
- **Python 3.12+** minimum version
- **Type hints** everywhere (`typing` module extensively used)
- **PEP 8** compliance with some exceptions
- **Black** code formatting (120 character line length)
- **isort** import sorting

### Naming Conventions
```python
# Classes: PascalCase
class RecordCrudEngine:
class ModuleInterface:

# Methods: snake_case
def create_record():
def validate_input():

# Variables: snake_case
user_id: str
module_name: str

# Constants: UPPER_CASE
MAX_PAGE_SIZE = 100
DEFAULT_TIMEOUT = 30

# Interfaces: PascalCase ending with Interface
RecordInterface, ModuleInterface, FieldInterface
```

### File Organization
```
# One class per file (when possible)
# Related functionality grouped in modules
# Clear import hierarchy
# __init__.py files for proper package structure
```

### Error Handling
- **Custom exceptions** in `core/errors.py`
- **Specific exception types** (ValidationError, PermissionError, etc.)
- **Context-rich error messages**
- **Logging** at appropriate levels

### Documentation
- **Docstrings** for all public methods
- **Type hints** for parameters and return values
- **README.md** for project overview
- **Inline comments** for complex logic

## Project Structure

```
platform/
│
├── core/                          # Framework core
│   ├── interfaces/                # Abstract contracts
│   │   ├── crud.py               # Record/Module/Field interfaces
│   │   ├── events.py             # Event system contracts
│   │   └── audit.py              # Audit logging contracts
│   │
│   ├── container.py              # DI container implementation
│   ├── context.py                # Request context management
│   ├── types.py                  # Domain models and types
│   ├── errors.py                 # Custom exceptions
│   └── logging.py                # Logging configuration
│
├── engines/                       # Business logic engines
│   └── crud/                     # CRUD operations engine
│       ├── service/              # Service implementations
│       │   ├── SqlAlchemyService.py  # All CRUD engines
│       │   └── __init__.py
│       │
│       ├── repository.py         # Data access layer
│       ├── schema.py             # Database schema definitions
│       ├── mappers.py            # Object mapping utilities
│       ├── validators.py         # Input validation logic
│       └── events.py             # Event definitions
│
├── transport/                     # API transport layer
│   └── crud_handlers.py          # HTTP request handlers
│
├── bootstrap/                     # Application bootstrap
│   └── local.py                  # DI container configuration
│
├── providers/                     # Infrastructure providers
└── apps/                         # Application modules
```

## Key Components

### 1. Container (`core/container.py`)
- **Thread-safe singleton** for service registration
- **Interface-to-implementation mapping**
- **Lazy instantiation** of services
- **Dependency resolution** with automatic injection

### 2. Context (`core/context.py`)
- **Thread-local storage** for request data
- **Tenant isolation** with tenant_id
- **User context** with user_id and roles
- **Request tracing** with request_id

### 3. Interfaces (`core/interfaces/crud.py`)
- **RecordInterface**: CRUD operations for records
- **ModuleInterface**: Module management operations
- **FieldInterface**: Field management operations
- **Abstract base classes** with full type hints

### 4. Services (`engines/crud/service/SqlAlchemyService.py`)
- **RecordCrudEngine**: Implements RecordInterface
- **ModuleCrudEngine**: Implements ModuleInterface
- **FieldCrudEngine**: Implements FieldInterface
- **Business logic orchestration**

### 5. Repository (`engines/crud/repository.py`)
- **Data access abstraction**
- **SQLAlchemy ORM integration**
- **Query building and execution**
- **Transaction management**

### 6. Schema (`engines/crud/schema.py`)
- **Dynamic table creation**
- **Column-based storage** for flexible schemas
- **Audit columns** (created_by, updated_by, timestamps)
- **Relationship management**

## Dependency Injection

### Registration Pattern
```python
from core.container import container
from core.interfaces.crud import RecordInterface
from engines.crud.service.SqlAlchemyService import RecordCrudEngine

# Register interface to implementation
container.register(RecordInterface, RecordCrudEngine)
```

### Resolution Pattern
```python
# Resolve service by interface
record_service = container.resolve(RecordInterface)

# Service is automatically instantiated with dependencies
record = record_service.create("users", {"name": "John"})
```

### Benefits
- **Testability**: Easy to mock interfaces
- **Flexibility**: Swap implementations without code changes
- **Separation of concerns**: Components depend on contracts, not implementations
- **Configuration management**: Centralized service wiring

## Database Layer

### Schema Design
- **Dynamic tables** created at runtime
- **Column-based storage** for flexible field definitions
- **Audit trail** with created_by/updated_by columns
- **Timestamps** with created_at/updated_at

### Repository Pattern
```python
class CrudRepository:
    def __init__(self, session: Session):
        self.session = session

    def insert_record(self, module_id: int, data: dict, user_id: str) -> RecordORM:
        # Create record with audit trail
        record = RecordORM(
            module_id=module_id,
            data=data,
            created_by=user_id,
            updated_by=user_id
        )
        self.session.add(record)
        self.session.commit()
        return record
```

### Query Building
- **SQLAlchemy Core** for complex queries
- **Dynamic field access** with column mapping
- **Pagination support** with limit/offset
- **Filtering and sorting** capabilities

## Service Layer

### Service Responsibilities
1. **Input validation** using validators
2. **Business rule enforcement**
3. **Coordination** between repositories
4. **Event publishing** for audit trails
5. **Domain object creation** and mapping

### Service Implementation Pattern
```python
class RecordCrudEngine(RecordInterface):
    def create(self, module: str, data: Dict[str, Any]) -> Record:
        # 1. Set context
        ctx = Context.current()

        # 2. Validate module exists
        modules = self.session.query(Module).all()
        module_obj = validate_module_exists(module, modules)

        # 3. Validate input data
        fields = self.repository.get_fields_for_module(module_obj.id)
        validated_data = validate_record_input(module, data, fields)

        # 4. Map to database format
        column_data = map_fields_to_columns(validated_data, fields)

        # 5. Persist record
        record_orm = self.repository.insert_record(
            module_obj.id, column_data, ctx.user_id
        )

        # 6. Create domain object
        domain_record = Record(
            id=record_orm.id,
            module=module,
            data=validated_data,
            created_at=record_orm.created_at,
            updated_at=record_orm.updated_at,
            created_by=record_orm.created_by,
            updated_by=record_orm.updated_by,
        )

        # 7. Publish event
        event_bus = container.resolve(EventBus)
        event_bus.publish(RECORD_CREATED, {
            "module": module,
            "record_id": domain_record.id,
            "data": domain_record.data,
        })

        return domain_record
```

## Interface-Driven Development

### Interface Definition
```python
from abc import ABC, abstractmethod
from typing import Any, Dict, List

class RecordInterface(ABC):
    @abstractmethod
    def create(self, module: str, data: Dict[str, Any]) -> Record:
        """Create a new record"""
        pass

    @abstractmethod
    def read(self, module: str, record_id: str) -> Record:
        """Read a record by ID"""
        pass

    # ... other methods
```

### Implementation
```python
class RecordCrudEngine(RecordInterface):
    def create(self, module: str, data: Dict[str, Any]) -> Record:
        # Implementation here
        pass
```

### Benefits
- **Contract enforcement** through abstract methods
- **Mocking support** for unit testing
- **Implementation flexibility** (multiple backends)
- **Clear API boundaries**

## Event-Driven Architecture

### Event Definition
```python
# engines/crud/events.py
RECORD_CREATED = "record.created"
RECORD_UPDATED = "record.updated"
RECORD_DELETED = "record.deleted"
```

### Event Publishing
```python
from core.interfaces.events import EventBus

event_bus = container.resolve(EventBus)
event_bus.publish(RECORD_CREATED, {
    "module": module,
    "record_id": record.id,
    "data": record.data,
})
```

### Event Consumption
- **Audit logging** automatically captures all events
- **Workflow triggers** can react to business events
- **Integration hooks** for external systems
- **Asynchronous processing** for performance

## Context Management

### Context Usage
```python
from core.context import Context

# Set context at request start
Context.set(
    tenant_id="tenant-123",
    user_id="user-456",
    roles=["admin", "user"],
    request_id="req-789"
)

# Access context anywhere in the call stack
ctx = Context.current()
user_id = ctx.user_id
tenant_id = ctx.tenant_id
```

### Thread Safety
- **Thread-local storage** prevents context leakage
- **Automatic cleanup** after request completion
- **Nested context support** for complex operations

## Error Handling

### Exception Hierarchy
```python
class CrudException(Exception):
    """Base exception for CRUD operations"""
    pass

class ValidationError(CrudException):
    """Input validation errors"""
    pass

class PermissionError(CrudException):
    """Authorization failures"""
    pass

class NotFoundError(CrudException):
    """Resource not found"""
    pass
```

### Error Propagation
```python
try:
    record = crud_service.create(module, data)
except ValidationError as e:
    return {"success": False, "error": {"type": "ValidationError", "message": str(e)}}
except PermissionError as e:
    return {"success": False, "error": {"type": "PermissionError", "message": str(e)}}
```

## Testing Strategy

### Unit Testing
- **Interface mocking** for isolated testing
- **Dependency injection** for test doubles
- **pytest** as testing framework
- **Coverage reporting** with minimum thresholds

### Integration Testing
- **Database integration** with test database
- **API endpoint testing** with test client
- **Event verification** in integration tests

### Test Structure
```
tests/
├── unit/
│   ├── test_services.py
│   ├── test_validators.py
│   └── test_mappers.py
├── integration/
│   ├── test_crud_operations.py
│   └── test_api_endpoints.py
└── fixtures/
    ├── sample_data.py
    └── test_database.py
```

## Development Workflow

### 1. Feature Development
1. **Create interface** if new contract needed
2. **Implement service** following interface contract
3. **Register in container** for dependency injection
4. **Add transport handlers** for API endpoints
5. **Write tests** for new functionality

### 2. Database Changes
1. **Update schema definitions** in `schema.py`
2. **Create migrations** if using migration tools
3. **Update repository methods** for new queries
4. **Update service layer** to use new data access
5. **Update validators** for new business rules

### 3. API Changes
1. **Update interfaces** for new contracts
2. **Implement service methods** following contracts
3. **Add transport handlers** with proper error handling
4. **Update context management** if needed
5. **Add event publishing** for audit trails

## Deployment Guidelines

### Environment Configuration
- **Environment variables** for sensitive data
- **Configuration files** for environment-specific settings
- **Secret management** integration (AWS Secrets Manager, etc.)

### Containerization
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "main.py"]
```

### Health Checks
- **Database connectivity** checks
- **Service dependency** verification
- **Memory and CPU** monitoring
- **Log aggregation** setup

### Monitoring
- **Structured logging** with correlation IDs
- **Metrics collection** (response times, error rates)
- **Alert configuration** for critical issues
- **Distributed tracing** for request tracking

---

## Quick Start for New Developers

1. **Clone the repository**
2. **Install dependencies**: `pip install -r requirements.txt`
3. **Set up development database**
4. **Run bootstrap**: `python bootstrap/local.py`
5. **Start development server**
6. **Run tests**: `pytest`
7. **Check code coverage**: `coverage report`

## Key Principles to Remember

1. **Always use interfaces** - Depend on abstractions, not implementations
2. **Context is king** - All operations need proper tenant/user context
3. **Events everywhere** - Publish events for all business operations
4. **Validate early** - Input validation at service layer boundaries
5. **Type everything** - Use type hints for better IDE support and documentation
6. **Test first** - Write tests before implementation
7. **Log meaningfully** - Include context in all log messages
8. **Handle errors gracefully** - Never expose internal errors to clients

This architecture provides a solid foundation for building scalable, maintainable business applications with clear separation of concerns and comprehensive testing support.

---

## File and Class Reference

### Core Framework Files

**core/container.py**
- `Container` class: Dependency injection container with singleton instance management and thread-safe registration/resolution

**core/context.py** 
- `Context` class: Immutable context object holding tenant_id, user_id, roles, request_id, and source for request-scoped data

**core/types.py**
- `Record` class: Immutable domain object representing a business record with id, module, data, and audit fields
- `RecordPage` class: Pagination wrapper for record lists with items, total count, page, and page_size

**core/config.py**
- Empty configuration file (placeholder for future configuration management)

**core/errors.py**
- Empty error handling file (placeholder for custom error classes)

**core/logging.py**
- Abstract logging interface (placeholder for logging implementation)

**core/permissions.py**
- Empty permissions file (placeholder for authorization logic)

**core/lifecycle.py**
- Empty lifecycle management file (placeholder for application startup/shutdown hooks)

### Core Interfaces

**core/interfaces/crud.py**
- `RecordInterface`: Abstract base class defining CRUD operations for records (create, read, update, delete, list, search)
- `ModuleInterface`: Abstract base class for module management (create_module, get_module_by_name, etc.)
- `FieldInterface`: Abstract base class for field management (create_field, get_fields_for_module, etc.)
- `PicklistInterface`: Abstract base class for picklist operations (create, update, list, search, delete)

**core/interfaces/events.py**
- `EventBus`: Abstract interface for publish/subscribe event system with publish() and subscribe() methods

**core/interfaces/policy.py**
- `PolicyService`: Runtime evaluation — `evaluate(intent) -> PolicyDecision`
- `PolicyAdminService`: Policy CRUD — create_policy, update_policy, delete_policy, list_policies

**core/interfaces/audit.py, iam.py, storage.py, workflow.py**
- Empty interface files (placeholders for future audit, identity, storage, and workflow features)

### CRUD Engine Files

**engines/crud/schema.py**
- SQLAlchemy ORM models: `Module`, `Field`, `Record`, `PickList`, `Layout`, `RelatedRecord` with relationships and constraints
- `FIELD_TYPE_CHOICES`: Constant defining all supported field types (text, number, email, select, multiselect, etc.)
- `Base`: Declarative base for all ORM models

**engines/crud/exceptions.py**
- Custom exception classes: `CrudException`, `ModuleNotFound`, `ModuleAlreadyExists`, `FieldNotFound`, `FieldAlreadyExists`, `ValidationError`, `ColumnLimitExceeded`, `PicklistNotFound`, `InvalidPicklistValue`, `PicklistFieldMismatch`, `RecordNotFound`

**engines/crud/repository.py**
- `CrudRepository` class: Data access layer with methods for modules, fields, records, and picklists using SQLAlchemy

**engines/crud/validators.py**
- Validation functions: `validate_input_data()`, `validate_record_input()`, `parse_string_value_by_field_type()`, `validate_picklist_ids()`, `validate_field_type_for_creation()`
- Input validation with type parsing and default value application

**engines/crud/mappers.py**
- Data mapping functions: `map_fields_to_columns()`, `map_columns_to_data()`, `map_data_to_columns()`
- Convert between field-based data structures and database column storage

**engines/crud/events.py**
- Event constants: `RECORD_CREATED`, `RECORD_UPDATED`, `RECORD_DELETED`

**engines/crud/hooks.py**
- Lifecycle hooks: `before_create()`, `after_create()` (placeholders for future extensions)

**engines/crud/service/SqlAlchemyService.py**
- `RecordCrudEngine` class: Main service implementing RecordInterface with create/read/update/delete operations
- `ModuleCrudEngine` class: Service implementing ModuleInterface for module management
- `FieldCrudEngine` class: Service implementing FieldInterface for field management

**engines/crud/service/PicklistService.py**
- `PicklistService` class: Service implementing PicklistInterface for picklist value management

### Policy Engine Files

**engines/policy/schema.py**
- SQLAlchemy models on CRUD `Base`: `Policy`, `PolicySubject`, `PolicyCondition`, `PolicyFieldPermission`
- One policy row = one atomic rule (effect, action, resource, priority, module_id nullable for global)

**engines/policy/repository.py**
- `PolicyRepository`: get_candidate_policies, get_policy_by_id, list_policies, insert_policy, update_policy, delete_policy

**engines/policy/compiler.py**
- `build_policy_condition_expression`, `build_policy_filter`: structured conditions → SQLAlchemy expressions (no raw SQL)

**engines/policy/service.py**
- `PolicyEngine`: Implements `PolicyService.evaluate()` and `PolicyAdminService` (create/update/delete/list)
- DENY overrides ALLOW; record_filter from ALLOW policies combined with OR; field permissions merged per spec

**engines/policy/exceptions.py**
- `AuthorizationError`, `PolicyNotFound`, `PolicyException`

### Transport Layer

**transport/crud_handlers.py**
- HTTP handler functions: `create_record()`, `read_record()`, `update_record()`, `delete_record()`, `list_records()`, `search_records()`
- Module handlers: `create_module()`, `get_module()`, `list_modules()`, `delete_module()`
- Field handlers: `create_field()`, `get_fields()`, `update_field()`, `delete_field()`
- Picklist handlers: `create_picklist()`, `update_picklist()`, `list_picklists()`, `delete_picklist()`

### Bootstrap

**bootstrap/local.py**
- Dependency injection setup: Registers policy (PolicyRepository, PolicyService, PolicyAdminService) then CRUD engines (Module, Field, Picklist, Layout, Record). Policy tables created with `Base.metadata.create_all`.

### Root Files

**__init__.py**
- Package initialization files (empty)

**ReadME.md**
- Project documentation and setup instructions

**requirements.txt**
- Python dependencies: SQLAlchemy, Pydantic, contextvars, typing-extensions

**pyproject.toml**
- Project configuration with build settings, dependencies, and development tools (pytest, black, mypy, etc.)

### Empty Directories
