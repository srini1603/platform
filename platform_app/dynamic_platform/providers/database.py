import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session
from ..core.context import Context

# Default to a safe placeholder or error if strict, but code says "Create or update... Use env var"
# I will use os.getenv with a fallback to the previous local default if needed, or better, strictly use the env var as requested.
# However, the user said "Use environment variable: PLATFORM_DATABASE_URL".
# I'll default to the one in bootstrap if not set, to avoid breaking existing standalone usage unless strictly required.
# Actually, the user PROMPT said "Use environment variable: PLATFORM_DATABASE_URL".

DEFAULT_SCHEMA = "test"

# Remove static schema from URL since we set it dynamically
DATABASE_URL = "postgresql://root@localhost:5432/platform"

DATABASE_URL = os.getenv("PLATFORM_DATABASE_URL", DATABASE_URL)
DEBUG_MODE = os.getenv("PLATFORM_DEBUG", "False").lower() in ("true", "1", "yes")

engine = create_engine(DATABASE_URL, echo=DEBUG_MODE)
SessionLocal = sessionmaker(bind=engine)
ScopedSession = scoped_session(SessionLocal)

@event.listens_for(engine, "checkout")
def set_search_path(dbapi_connection, connection_record, connection_proxy):
    try:
        ctx = Context.current()
        schema = ctx.schema_name
    except (RuntimeError, AttributeError):
        # Fallback if context is not set (e.g. system usage, startup)
        schema = DEFAULT_SCHEMA
    
    cursor = dbapi_connection.cursor()
    # Sanitize schema name to prevent SQL injection (basic alphanumeric check)
    if not schema.isalnum():
        schema = DEFAULT_SCHEMA
        
    # Only set search_path for PostgreSQL
    if engine.dialect.name != 'sqlite':
        cursor.execute(f"SET search_path TO {schema}")
    cursor.close()

class SessionProvider:
    def __new__(cls):
        return ScopedSession
