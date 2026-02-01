from typing import Type, Dict, Any, Callable, Optional, get_type_hints
from enum import Enum
from threading import RLock
import inspect


class Scope(Enum):
    SINGLETON = "singleton"
    TRANSIENT = "transient"


class ContainerError(Exception):
    pass


class Provider:
    def __init__(
        self,
        factory: Callable,
        scope: Scope = Scope.SINGLETON,
    ):
        self.factory = factory
        self.scope = scope
        self.instance: Any = None


class Container:
    def __init__(self):
        self._providers: Dict[Type, Provider] = {}
        self._lock = RLock()

    # -----------------------------
    # REGISTRATION
    # -----------------------------

    def register(
        self,
        interface: Type,
        implementation: Optional[Type] = None,
        *,
        factory: Optional[Callable] = None,
        scope: Scope = Scope.SINGLETON,
    ) -> None:
        """
        Register a dependency.

        Example:
            container.register(
                RecordInterface,
                RecordCrudEngine,
                scope=Scope.SINGLETON
            )
        """
        if not implementation and not factory:
            raise ContainerError("Either implementation or factory is required")

        if implementation:
            factory = self._build_factory(implementation)

        with self._lock:
            self._providers[interface] = Provider(factory=factory, scope=scope)

    def register_instance(self, interface: Type, instance: Any) -> None:
        with self._lock:
            provider = Provider(factory=lambda: instance, scope=Scope.SINGLETON)
            provider.instance = instance
            self._providers[interface] = provider

    # -----------------------------
    # RESOLUTION
    # -----------------------------

    def resolve(self, interface: Type) -> Any:
        with self._lock:
            provider = self._providers.get(interface)

            if not provider:
                raise ContainerError(f"No provider registered for {interface}")

            if provider.scope == Scope.SINGLETON:
                if provider.instance is None:
                    provider.instance = provider.factory()
                return provider.instance

            if provider.scope == Scope.TRANSIENT:
                return provider.factory()

            raise ContainerError(f"Unsupported scope {provider.scope}")

    # -----------------------------
    # INTERNALS
    # -----------------------------

    def _build_factory(self, cls: Type) -> Callable:
        """
        Build a constructor-injected factory from type hints.
        """

        sig = inspect.signature(cls.__init__)
        type_hints = get_type_hints(cls.__init__)

        def factory():
            kwargs = {}

            for name, param in sig.parameters.items():
                if name == "self":
                    continue

                if name not in type_hints:
                    raise ContainerError(
                        f"Missing type hint for parameter '{name}' in {cls.__name__}"
                    )

                dependency_type = type_hints[name]
                kwargs[name] = self.resolve(dependency_type)

            return cls(**kwargs)

        return factory

    # -----------------------------
    # TESTING
    # -----------------------------

    def override(
        self,
        interface: Type,
        *,
        implementation: Optional[Type] = None,
        factory: Optional[Callable] = None,
        instance: Optional[Any] = None,
    ):
        with self._lock:
            self._providers.pop(interface, None)

        if instance is not None:
            self.register_instance(interface, instance)
        else:
            self.register(interface, implementation, factory=factory)

    def clear_singletons(self):
        with self._lock:
            for provider in self._providers.values():
                provider.instance = None


# Global container
container = Container()
