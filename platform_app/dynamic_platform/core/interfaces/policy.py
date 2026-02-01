from abc import ABC, abstractmethod
from ..types import PolicyIntent, PolicyDecision
from typing import List

class PolicyService(ABC):

    @abstractmethod
    def evaluate(self, intent: PolicyIntent) -> PolicyDecision:
        pass

class PolicyAdminService(ABC):
    """
    Manages policy configuration (CRUD).
    Used by admin APIs, setup scripts, migrations.
    """

    @abstractmethod
    def create_policy(self, policy_data: dict) -> str:
        pass

    @abstractmethod
    def update_policy(self, policy_id: str, policy_data: dict) -> None:
        pass

    @abstractmethod
    def delete_policy(self, policy_id: str) -> None:
        pass

    @abstractmethod
    def list_policies(self, module_id: str) -> List[dict]:
        pass

    