#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    # START FIX: Shadowing 'platform' stdlib
    import sys
    import os
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    # 1. Temporarily remove BASE_DIR from path to allow stdlib import
    if BASE_DIR in sys.path:
        sys.path.remove(BASE_DIR)
        
    # 2. Import stdlib platform
    import platform
    
    # 3. Restore BASE_DIR for Django project
    if BASE_DIR not in sys.path:
        sys.path.append(BASE_DIR)
        
    # 4. Add platform folder to path for internal modules (core, engines)
    PLATFORM_DIR = os.path.join(BASE_DIR, 'platform')
    if PLATFORM_DIR not in sys.path:
        sys.path.append(PLATFORM_DIR)
    # END FIX

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'platform_app.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
