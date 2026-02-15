from typing import List
from sqlalchemy.orm import Session

from .....core.context import Context
from .....core.types import PolicyIntent, PolicyAction, CoreResources
from .....core.interfaces.crud import ModuleInterface
from .....core.interfaces.policy import PolicyService as PolicyServiceInterface
from ...repository import CrudRepository
from ...validators import validate_module_uniqueness
from ...schema import Module
from ...exceptions import ModuleDeletionNotAllowed
from dynamic_platform.engines.policy.exceptions import AuthorizationError

class ModuleCrudEngine(ModuleInterface):
    """Service for managing modules"""

    def __init__(self, session: Session, repository: CrudRepository, policy_service: PolicyServiceInterface):
        self.session: Session = session
        self.repository = repository
        self.policy_service = policy_service

    def create_module(self, name: str, description: str = None) -> Module:
        """Create a new module"""
        ctx = Context.current()

        # 1. Policy check (before DB)
        intent = PolicyIntent(action=PolicyAction.CREATE, resource=CoreResources.MODULE, module_id=None)
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            raise AuthorizationError("Access denied")

        # 2. Validate uniqueness
        modules = self.session.query(Module).all()
        validate_module_uniqueness(name, modules)

        # 3. Create module
        module_orm = self.repository.create_module(name, description, ctx.user_id)
        return module_orm

    def get_module_by_name(self, name: str) -> Module:
        """Get module by name"""
        intent = PolicyIntent(action=PolicyAction.READ, resource=CoreResources.MODULE, module_id=None)
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            raise AuthorizationError("Access denied")
        return self.repository.get_module_by_name(name)

    def list_modules(self) -> List[Module]:
        """List all modules"""
        intent = PolicyIntent(action=PolicyAction.READ, resource=CoreResources.MODULE, module_id=None)
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            return []
        return self.session.query(Module).all()

    def delete_module(self, name: str) -> None:
        """Delete a module if it has no records"""
        ctx = Context.current()

        # 1. Get module
        module_obj = self.repository.get_module_by_name(name)

        # 2. Policy check (before DB)
        intent = PolicyIntent(
            action=PolicyAction.DELETE,
            resource=CoreResources.MODULE,
            module_id=module_obj.id,
        )
        decision = self.policy_service.evaluate(intent)
        if not decision.allow:
            raise AuthorizationError("Access denied")

        # 3. Check if module has records
        record_count = self.repository.count_records_for_module(module_obj.id)
        if record_count > 0:
            raise ModuleDeletionNotAllowed(name)

        # 4. Delete module (cascade will delete fields)
        self.session.delete(module_obj)
        self.session.commit()
