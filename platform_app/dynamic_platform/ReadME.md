# Platform Framework

A modular, multi-tenant platform framework for building scalable business applications with consistent CRUD operations, permissions, workflows, and audit trails.

## Overview

Platform is a clean architecture framework designed to accelerate development of enterprise-grade business applications. It provides a standardized foundation with pluggable components, allowing teams to focus on business logic rather than infrastructure concerns.

### Key Features

- **Multi-tenant Architecture**: Built-in tenant isolation and context management
- **Clean Architecture**: Clear separation of concerns with interfaces, engines, and providers
- **Dependency Injection**: Thread-safe service container for loose coupling
- **Type Safety**: Comprehensive type hints throughout the codebase
- **Event-Driven**: Asynchronous event system for workflows and integrations
- **Pluggable Providers**: Support for multiple infrastructure backends (local, AWS, GCP)
- **Permission System**: Role-based access control with fine-grained permissions
- **Audit Trail**: Complete audit logging for compliance and debugging
- **Workflow Engine**: Business process automation with DSL support

## Architecture

The platform follows a layered architecture pattern:

```
HTTP/CLI/gRPC Transport
         │
         ▼
    Context Layer
    (tenant, user, request)
         │
         ▼
   Service Interfaces
   (CRUD, Workflow, IAM)
         │
         ▼
     Engine Layer
   (business logic)
         │
         ▼
   Provider Layer
 (database, storage, events)
         │
         ▼
   Event Bus
         │
         ▼
  Workflow/Audit Engines
```

### Core Components

#### Transport Layer
- **HTTP**: Django REST Framework or FastAPI implementations
- **gRPC**: High-performance RPC interfaces
- **CLI**: Command-line tools for administration and automation

#### Core Layer
- **Interfaces**: Abstract contracts for all major components
- **Container**: Dependency injection and service registry
- **Context**: Thread-safe request context with tenant/user information
- **Permissions**: Authorization and access control logic
- **Types**: Common data structures and domain models

#### Engine Layer
- **CRUD Engine**: Data operations with validation, permissions, and events
- **Workflow Engine**: Business process automation with DSL
- **IAM Engine**: Identity and access management
- **Audit Engine**: Compliance and activity logging
- **Event Engine**: Asynchronous event processing

#### Provider Layer
- **Local**: In-memory, filesystem, and local services for development
- **AWS**: Cloud-native implementations using S3, Step Functions, SNS
- **GCP**: Google Cloud Platform integrations

#### Application Layer
- **CRM**: Customer relationship management
- **HRMS**: Human resource management system
- **Inventory**: Warehouse and supply chain management

## Technology Stack

- **Python 3.12+**
- **SQLAlchemy**: Database ORM and query building
- **Django/FastAPI**: Web frameworks (planned)
- **Celery**: Background task processing (planned)
- **Redis/RabbitMQ**: Message queuing (planned)
- **Docker/Kubernetes**: Container orchestration (planned)

## Project Structure

```
platform/
│
├── core/                          # Core framework components
│   ├── interfaces/                # Abstract interfaces
│   │   ├── crud.py               # CRUD operations contract
│   │   ├── workflow.py           # Workflow engine contract
│   │   ├── iam.py                # Identity management contract
│   │   ├── storage.py            # Storage operations contract
│   │   ├── events.py             # Event system contract
│   │   ├── audit.py              # Audit logging contract
│   │   └── policy.py             # Policy evaluation contract
│   │
│   ├── container.py              # Dependency injection container
│   ├── context.py                # Request context management
│   ├── permissions.py            # Authorization logic
│   ├── types.py                  # Common data types
│   ├── config.py                 # Configuration management
│   ├── errors.py                 # Custom exceptions
│   ├── lifecycle.py              # Application lifecycle
│   └── logging.py                # Logging configuration
│
├── engines/                       # Business logic implementations
│   ├── crud/                     # CRUD operations engine
│   │   ├── service.py            # Main CRUD service
│   │   ├── repository.py         # Data access layer
│   │   ├── schema.py             # Dynamic schema management
│   │   ├── query.py              # Query building
│   │   ├── validators.py         # Data validation
│   │   ├── hooks.py              # Lifecycle hooks
│   │   └── events.py             # CRUD event definitions
│   │
│   ├── workflow/                 # Workflow automation engine
│   │   ├── dsl.py                # Domain-specific language
│   │   ├── executor.py           # Workflow execution
│   │   └── state.py              # State management
│   │
│   ├── iam/                      # Identity & access management
│   │   ├── policy.py             # Policy definitions
│   │   └── evaluator.py          # Policy evaluation
│   │
│   ├── audit/                    # Audit logging engine
│   └── events/                   # Event processing engine
│
├── providers/                     # Infrastructure implementations
│   ├── local/                    # Local development providers
│   │   ├── workflow_celery.py    # Celery-based workflows
│   │   ├── storage_fs.py         # Filesystem storage
│   │   └── events_inmemory.py    # In-memory event bus
│   │
│   ├── aws/                      # AWS cloud providers
│   │   ├── workflow_stepfn.py    # Step Functions workflows
│   │   ├── storage_s3.py         # S3 object storage
│   │   └── events_sns.py         # SNS event publishing
│   │
│   └── gcp/                      # Google Cloud providers
│
├── transport/                     # API transport layers
│   ├── http/                     # REST API implementations
│   ├── grpc/                     # gRPC services
│   └── cli/                      # Command-line interfaces
│
├── apps/                         # Business applications
│   ├── crm/                      # Customer relationship management
│   ├── hrms/                     # Human resource management
│   └── inventory/                # Inventory management
│
├── bootstrap/                     # Application bootstrapping
│   ├── local.py                  # Local development setup
│   ├── aws.py                    # AWS deployment config
│   └── onprem.py                 # On-premises setup
│
├── tests/                        # Test suites
├── docs/                         # Documentation
├── scripts/                      # Utility scripts
├── requirements.txt              # Python dependencies
├── pyproject.toml               # Project configuration
└── docker/                       # Container definitions
```

## Getting Started

### Prerequisites

- Python 3.12+
- pip
- Virtual environment (recommended)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd platform
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run bootstrap**
   ```bash
   python bootstrap/local.py
   ```

### Basic Usage

```python
from core.container import container
from core.interfaces.crud import RecordInterface
from core.context import Context

# Set request context
Context.set(
    tenant_id="tenant-123",
    user_id="user-456",
    roles=["admin"],
    request_id="req-789"
)

# Get CRUD service
crud_service = container.resolve(RecordInterface)

# Create a record
record = crud_service.create("users", {"name": "John Doe", "email": "john@example.com"})
print(f"Created: {record.id}")

# Read a record
user = crud_service.read("users", record.id)
print(f"User: {user.data}")

# Update a record
updated = crud_service.update("users", record.id, {"name": "Jane Doe"})
print(f"Updated: {updated.data['name']}")

# Delete a record
deleted = crud_service.delete("users", record.id)
print(f"Deleted: {deleted}")
```

## Current Implementation Status

### ✅ Completed
- **Core Framework**: DI container, context management, type definitions
- **CRUD Interface**: Abstract CRUD operations with type hints
- **SQLAlchemy CRUD Engine**: Basic create/read/update/delete with validation
- **Record Type**: Domain model for business entities
- **Local Bootstrap**: Development environment setup

### 🚧 In Progress
- **Schema Management**: Dynamic field and module definitions
- **Permission System**: Basic role-based access control
- **Event System**: Asynchronous event publishing

### 📋 Planned
- **Workflow Engine**: DSL-based business process automation
- **IAM Engine**: Advanced identity and access management
- **Audit Engine**: Comprehensive audit logging
- **HTTP Transport**: Django/FastAPI REST APIs
- **Provider Implementations**: AWS, GCP integrations
- **Business Applications**: CRM, HRMS, Inventory modules

## Roadmaps

### Phase 1: Core Completion (Q1 2026)
- [ ] Complete CRUD engine with full validation and permissions
- [ ] Implement schema management system
- [ ] Add comprehensive error handling
- [ ] Create HTTP transport layer (FastAPI)
- [ ] Add basic authentication and authorization

### Phase 2: Workflow & Events (Q2 2026)
- [ ] Build workflow DSL and executor
- [ ] Implement event-driven architecture
- [ ] Add audit logging engine
- [ ] Create workflow designer UI
- [ ] Add background job processing (Celery)

### Phase 3: Enterprise Features (Q3 2026)
- [ ] Multi-tenant data isolation
- [ ] Advanced permission policies
- [ ] API rate limiting and throttling
- [ ] Data export/import capabilities
- [ ] Real-time notifications

### Phase 4: Cloud & Scale (Q4 2026)
- [ ] AWS provider implementations
- [ ] GCP provider implementations
- [ ] Kubernetes deployment configurations
- [ ] Auto-scaling and load balancing
- [ ] Multi-region support

### Phase 5: Applications (2027)
- [ ] CRM application module
- [ ] HRMS application module
- [ ] Inventory management module
- [ ] Custom application framework
- [ ] Marketplace for third-party apps

### Phase 6: Advanced Features (2027+)
- [ ] AI/ML integrations
- [ ] Advanced analytics and reporting
- [ ] Mobile application support
- [ ] IoT device integration
- [ ] Blockchain integration for audit trails

## Development Guidelines

### Code Style
- Follow PEP 8 with Black formatting
- Use type hints throughout
- Write comprehensive docstrings
- Maintain test coverage > 80%

### Architecture Principles
- **Dependency Inversion**: Depend on abstractions, not concretions
- **Single Responsibility**: Each class/module has one reason to change
- **Open/Closed**: Open for extension, closed for modification
- **Interface Segregation**: Clients depend only on methods they use

### Testing
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=platform --cov-report=html

# Run specific tests
pytest tests/test_crud.py
```

### Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For questions and support:
- 📧 Email: support@platform-framework.com
- 📖 Documentation: [docs.platform-framework.com](https://docs.platform-framework.com)
- 🐛 Issues: [GitHub Issues](https://github.com/platform/framework/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/platform/framework/discussions)