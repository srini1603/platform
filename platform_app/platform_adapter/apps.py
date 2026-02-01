from django.apps import AppConfig
import sys
import os

from dynamic_platform.core.container import container
from dynamic_platform.providers.database import engine
from dynamic_platform.engines.crud.schema import Base
from dynamic_platform.bootstrap.local import init_local


class PlatformAdapterConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'platform_adapter'

    def ready(self):
        try:
            # Register Session provider
            init_local()
            
            Base.metadata.create_all(bind=engine)
            
            print("Platform initialized successfully.")
        except ImportError as e:
            print(f"Platform initialization failed: {e}")
            pass
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Platform error: {e}")
