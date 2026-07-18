"""Mining Graph Configuration & Factory — Hardened.

Single bounded construction point for graph backends. No agent or
orchestration component creates a repository implementation directly.

Hardened requirements:
- Strict backend validation: unknown values → GraphConfigurationError (no silent fallback)
- Environment-aware policy: production prohibits memory backend
- Startup validation before repository construction
- Typed, actionable errors on all configuration failures

Usage:
    config = MiningGraphConfig.from_env()
    config.validate()  # Raises GraphConfigurationError on invalid config
    factory = GraphRepositoryFactory(config)
    graph = factory.create_graph(tenant_id="t1", job_id="j1")
"""
from __future__ import annotations
import os
from dataclasses import dataclass
from enum import Enum
from typing import Any


# ═══════════════════════════════════════════
# Enums
# ═══════════════════════════════════════════

class GraphBackend(str, Enum):
    """Supported graph backends. Only these two values are valid."""
    SQLITE = "sqlite"
    MEMORY = "memory"


class RuntimeEnvironment(str, Enum):
    """Runtime environment classification."""
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


# ═══════════════════════════════════════════
# Exceptions
# ═══════════════════════════════════════════

class GraphConfigurationError(Exception):
    """Raised when graph configuration is invalid.

    Always includes:
    - The invalid value received
    - The list of supported values
    - The environment mode
    - The configuration source where available
    """
    def __init__(
        self,
        message: str,
        invalid_value: str = "",
        supported_values: list[str] | None = None,
        environment: str = "",
        source: str = "",
    ):
        detail = message
        if invalid_value:
            detail += f" (received: '{invalid_value}')"
        if supported_values:
            detail += f" (supported: {supported_values})"
        if environment:
            detail += f" (environment: {environment})"
        if source:
            detail += f" (source: {source})"
        super().__init__(detail)
        self.invalid_value = invalid_value
        self.supported_values = supported_values or []
        self.environment = environment
        self.source = source


class GraphRepositoryFactoryError(Exception):
    """Raised when graph backend initialization fails at runtime."""
    pass


# ═══════════════════════════════════════════
# Environment Policy
# ═══════════════════════════════════════════

# Which backends are allowed per environment
ENVIRONMENT_BACKEND_POLICY: dict[RuntimeEnvironment, dict[str, Any]] = {
    RuntimeEnvironment.PRODUCTION: {
        "allowed": [GraphBackend.SQLITE],
        "disallowed": [GraphBackend.MEMORY],
        "default": GraphBackend.SQLITE,
    },
    RuntimeEnvironment.STAGING: {
        "allowed": [GraphBackend.SQLITE],
        "disallowed": [GraphBackend.MEMORY],
        "default": GraphBackend.SQLITE,
    },
    RuntimeEnvironment.TEST: {
        "allowed": [GraphBackend.MEMORY, GraphBackend.SQLITE],
        "disallowed": [],
        "default": GraphBackend.MEMORY,
    },
    RuntimeEnvironment.DEVELOPMENT: {
        "allowed": [GraphBackend.MEMORY, GraphBackend.SQLITE],
        "disallowed": [],
        "default": GraphBackend.MEMORY,
    },
}


# ═══════════════════════════════════════════
# MiningGraphConfig
# ═══════════════════════════════════════════

# Valid backend strings (canonical, case-insensitive matching)
_VALID_BACKENDS = {b.value: b for b in GraphBackend}


@dataclass
class MiningGraphConfig:
    """Configuration for the mining graph backend.

    Environment variables:
        MINING_GRAPH_BACKEND: "sqlite" or "memory" (required in production)
        MINING_GRAPH_DATABASE_PATH: path to SQLite database
        MINING_GRAPH_ENVIRONMENT: "development" | "test" | "staging" | "production"
            (defaults to "development")
    """
    backend: GraphBackend = GraphBackend.SQLITE
    database_path: str = ""
    environment: RuntimeEnvironment = RuntimeEnvironment.DEVELOPMENT

    # ── Validation ──

    def validate(self) -> None:
        """Validate configuration before repository construction.

        Must be called before GraphRepositoryFactory.create_repository().
        The factory calls this automatically.

        Raises:
            GraphConfigurationError: If any validation rule fails
        """
        self._validate_backend_allowed()
        self._validate_sqlite_path()

    def _validate_backend_allowed(self) -> None:
        """Check the selected backend is permitted in the current environment."""
        policy = ENVIRONMENT_BACKEND_POLICY.get(self.environment)
        if policy is None:
            raise GraphConfigurationError(
                f"Unknown runtime environment: '{self.environment.value}'",
                invalid_value=self.environment.value,
                supported_values=[e.value for e in RuntimeEnvironment],
                environment=self.environment.value,
            )

        if self.backend in policy["disallowed"]:
            raise GraphConfigurationError(
                f"Backend '{self.backend.value}' is prohibited in "
                f"'{self.environment.value}' environment",
                invalid_value=self.backend.value,
                supported_values=[b.value for b in policy["allowed"]],
                environment=self.environment.value,
            )

        if self.backend not in policy["allowed"]:
            raise GraphConfigurationError(
                f"Backend '{self.backend.value}' is not permitted in "
                f"'{self.environment.value}' environment",
                invalid_value=self.backend.value,
                supported_values=[b.value for b in policy["allowed"]],
                environment=self.environment.value,
            )

    def _validate_sqlite_path(self) -> None:
        """Validate SQLite database path requirements."""
        if self.backend != GraphBackend.SQLITE:
            return

        if not self.database_path:
            raise GraphConfigurationError(
                "SQLite backend requires a database path",
                invalid_value="<empty>",
                supported_values=["<valid filesystem path>", ":memory:"],
                environment=self.environment.value,
            )

        # Check parent directory accessibility (best-effort, don't create yet)
        if self.database_path != ":memory:":
            db_dir = os.path.dirname(self.database_path)
            if db_dir and not os.path.isdir(db_dir):
                # Directory doesn't exist — warn but don't fail here
                # (the factory will attempt to create it)
                pass

    # ── Properties ──

    def is_production(self) -> bool:
        return self.environment == RuntimeEnvironment.PRODUCTION

    def is_staging(self) -> bool:
        return self.environment == RuntimeEnvironment.STAGING

    def to_dict(self) -> dict[str, Any]:
        return {
            "backend": self.backend.value,
            "database_path": self.database_path,
            "environment": self.environment.value,
            "is_production": self.is_production(),
        }

    @property
    def backend_label(self) -> str:
        """Human-readable backend description for startup metadata."""
        if self.backend == GraphBackend.SQLITE:
            return f"sqlite ({self.database_path})"
        return "memory"

    # ── Factory Methods ──

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> MiningGraphConfig:
        """Create configuration from environment variables.

        Strict validation: unknown backend values raise GraphConfigurationError.
        No silent correction. No automatic fallback.

        Environment variables:
            MINING_GRAPH_BACKEND: "sqlite" or "memory"
            MINING_GRAPH_DATABASE_PATH: filesystem path for SQLite
            MINING_GRAPH_ENVIRONMENT: "development" | "test" | "staging" | "production"

        Args:
            env: Dict of environment variables (defaults to os.environ)

        Returns:
            Configured MiningGraphConfig (not yet validated — call .validate())

        Raises:
            GraphConfigurationError: If backend value is invalid
        """
        if env is None:
            env = dict(os.environ)

        # Parse environment
        env_str = env.get("MINING_GRAPH_ENVIRONMENT", "development").strip().lower()
        try:
            environment = RuntimeEnvironment(env_str)
        except ValueError:
            raise GraphConfigurationError(
                f"Unknown runtime environment",
                invalid_value=env_str,
                supported_values=[e.value for e in RuntimeEnvironment],
                environment=env_str,
                source="MINING_GRAPH_ENVIRONMENT",
            )

        # Parse backend — strict: no fallback on unknown values
        backend_str = env.get("MINING_GRAPH_BACKEND", "").strip().lower()

        if not backend_str:
            # No backend specified — use environment default
            policy = ENVIRONMENT_BACKEND_POLICY[environment]
            backend = policy["default"]
        else:
            backend = _VALID_BACKENDS.get(backend_str)
            if backend is None:
                raise GraphConfigurationError(
                    f"Invalid graph backend",
                    invalid_value=backend_str,
                    supported_values=list(_VALID_BACKENDS.keys()),
                    environment=environment.value,
                    source="MINING_GRAPH_BACKEND",
                )

        # Parse database path
        db_path = env.get("MINING_GRAPH_DATABASE_PATH", "").strip()
        if not db_path and backend == GraphBackend.SQLITE:
            db_path = os.path.join(os.getcwd(), "data", "mining_graph.db")

        return cls(backend=backend, database_path=db_path, environment=environment)

    @classmethod
    def production(cls, database_path: str = "") -> MiningGraphConfig:
        """Create a production configuration (SQLite only)."""
        return cls(
            backend=GraphBackend.SQLITE,
            database_path=database_path or os.path.join(
                os.getcwd(), "data", "mining_graph.db"
            ),
            environment=RuntimeEnvironment.PRODUCTION,
        )

    @classmethod
    def staging(cls, database_path: str = "") -> MiningGraphConfig:
        """Create a staging configuration (SQLite only)."""
        return cls(
            backend=GraphBackend.SQLITE,
            database_path=database_path or os.path.join(
                os.getcwd(), "data", "mining_graph.db"
            ),
            environment=RuntimeEnvironment.STAGING,
        )

    @classmethod
    def development(cls) -> MiningGraphConfig:
        """Create a development configuration (memory default, SQLite allowed)."""
        return cls(
            backend=GraphBackend.MEMORY,
            environment=RuntimeEnvironment.DEVELOPMENT,
        )

    @classmethod
    def test(cls) -> MiningGraphConfig:
        """Create a test configuration (memory default, SQLite allowed)."""
        return cls(
            backend=GraphBackend.MEMORY,
            environment=RuntimeEnvironment.TEST,
        )

    @classmethod
    def memory(cls) -> MiningGraphConfig:
        """Create an in-memory configuration (backward-compatible shorthand).

        Environment defaults to TEST for backward compatibility with existing tests.
        """
        return cls(
            backend=GraphBackend.MEMORY,
            environment=RuntimeEnvironment.TEST,
        )


# ═══════════════════════════════════════════
# Graph Repository Factory
# ═══════════════════════════════════════════

class GraphRepositoryFactory:
    """Single bounded construction point for graph repositories and graphs.

    All graph consumers call this factory — never create repositories directly.
    Configuration is validated before any repository is constructed.
    """

    def __init__(self, config: MiningGraphConfig):
        # Validate on construction — fail before any repository is created
        config.validate()
        self._config = config
        self._repositories: dict[str, Any] = {}

    @property
    def config(self) -> MiningGraphConfig:
        return self._config

    def create_repository(self) -> Any:
        """Create or retrieve a GraphRepository for the configured backend.

        Returns:
            SQLiteGraphRepository or InMemoryGraphRepository

        Raises:
            GraphRepositoryFactoryError: If SQLite initialization fails
            GraphConfigurationError: If configuration is invalid (caught in __init__)
        """
        if self._config.backend == GraphBackend.MEMORY:
            return self._create_memory_repository()
        if self._config.backend == GraphBackend.SQLITE:
            return self._create_sqlite_repository()
        # Should never reach here — validate() catches unsupported backends
        raise GraphRepositoryFactoryError(
            f"Unknown backend: {self._config.backend}"
        )

    def _create_sqlite_repository(self) -> Any:
        from synthera.enterprise.mining.sqlite_graph_repository import SQLiteGraphRepository

        db_path = self._config.database_path

        if db_path and db_path != ":memory:":
            db_dir = os.path.dirname(db_path)
            if db_dir:
                try:
                    os.makedirs(db_dir, exist_ok=True)
                except OSError as e:
                    raise GraphRepositoryFactoryError(
                        f"Cannot create database directory '{db_dir}': {e}"
                    ) from e

        try:
            repo = SQLiteGraphRepository(db_path)
            repo.initialize()
            return repo
        except Exception as e:
            raise GraphRepositoryFactoryError(
                f"SQLite graph backend initialization failed at "
                f"'{db_path}': {e}. No fallback to memory."
            ) from e

    def _create_memory_repository(self) -> Any:
        from synthera.enterprise.mining.inmemory_graph_repository import InMemoryGraphRepository

        repo = InMemoryGraphRepository()
        repo.initialize()
        return repo

    def create_graph(self, tenant_id: str, job_id: str,
                     repository: Any | None = None) -> Any:
        from synthera.enterprise.mining.persistent_graph import PersistentRelationshipGraph

        if repository is None:
            repository = self.create_repository()

        return PersistentRelationshipGraph(
            repository=repository,
            tenant_id=tenant_id,
            job_id=job_id,
        )

    def create_graph_for_existing_repo(self, repository: Any,
                                       tenant_id: str, job_id: str) -> Any:
        from synthera.enterprise.mining.persistent_graph import PersistentRelationshipGraph

        return PersistentRelationshipGraph(
            repository=repository,
            tenant_id=tenant_id,
            job_id=job_id,
        )

    def close_all(self) -> None:
        for repo in self._repositories.values():
            try:
                repo.close()
            except Exception:
                pass
        self._repositories.clear()


def create_graph_from_env(tenant_id: str, job_id: str,
                          env: dict[str, str] | None = None) -> Any:
    """One-liner to create a graph from environment configuration.

    Raises GraphConfigurationError on invalid configuration.
    """
    config = MiningGraphConfig.from_env(env)
    factory = GraphRepositoryFactory(config)
    return factory.create_graph(tenant_id=tenant_id, job_id=job_id)
