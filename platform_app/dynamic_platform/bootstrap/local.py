from ..core.container import container, Scope
from ..core.interfaces.crud import RecordInterface, ModuleInterface, FieldInterface, PicklistInterface, LayoutInterface
from ..core.interfaces.policy import PolicyService as PolicyServiceInterface
from ..core.interfaces.policy import PolicyAdminService as PolicyAdminServiceInterface
from ..engines.crud.service.SqlAlchemyService import RecordCrudEngine, ModuleCrudEngine, FieldCrudEngine , PicklistService, LayoutCrudEngine
from sqlalchemy.orm import Session
from dynamic_platform.providers.database import SessionLocal
from ..engines.crud.repository import CrudRepository
from ..engines.crud.schema import Base, Record
from ..engines.policy import PolicyEngine, PolicyRepository
from ..engines.policy.schema import Policy  # noqa: F401 - register tables on Base.metadata
from ..providers.database import engine



def init_local():
    """
    Composition root for local / Django runtime.
    This function wires the entire dependency graph.
    """

    # ----------------------------------
    # DATABASE
    # ----------------------------------

    # SQLAlchemy Session (TRANSIENT — per resolution)
    container.register(
        Session,
        factory=lambda: SessionLocal(),
        scope=Scope.TRANSIENT,
    )

    # ----------------------------------
    # REPOSITORIES
    # ----------------------------------

    container.register(
        CrudRepository,
        CrudRepository,
        scope=Scope.TRANSIENT,
    )

    # ----------------------------------
    # POLICY (before CRUD engines that depend on it)
    # ----------------------------------

    container.register(
        PolicyRepository,
        PolicyRepository,
        scope=Scope.TRANSIENT,
    )

    def _policy_engine_factory():
        session = container.resolve(Session)
        repo = container.resolve(PolicyRepository)
        return PolicyEngine(session=session, repository=repo, record_table=Record)

    container.register(
        PolicyServiceInterface,
        factory=_policy_engine_factory,
        scope=Scope.SINGLETON,
    )
    container.register(
        PolicyAdminServiceInterface,
        factory=lambda: container.resolve(PolicyServiceInterface),
        scope=Scope.SINGLETON,
    )

    # ----------------------------------
    # SERVICES (STATELESS → SINGLETON)
    # ----------------------------------

    container.register(
        ModuleInterface,
        ModuleCrudEngine,
        scope=Scope.SINGLETON,
    )

    container.register(
        FieldInterface,
        FieldCrudEngine,
        scope=Scope.SINGLETON,
    )

    container.register(
        PicklistInterface,
        PicklistService,
        scope=Scope.SINGLETON,
    )

    container.register(
        LayoutInterface,
        LayoutCrudEngine,
        scope=Scope.SINGLETON,
    )

    container.register(
        RecordInterface,
        RecordCrudEngine,
        scope=Scope.SINGLETON,
    )

    Base.metadata.create_all(bind=engine)





# PLATFORM_DATABASE_URL=sqlite:///platform_test.db ../.venv/bin/python manage.py runserver 8001 --noreload
# PLATFORM_DATABASE_URL=postgresql://root@localhost:5432/platform?options=-csearch_path%3Dtest ../.venv/bin/python manage.py runserver