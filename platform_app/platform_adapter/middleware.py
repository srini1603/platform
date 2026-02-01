import contextvars
from django.utils.deprecation import MiddlewareMixin
from dynamic_platform.core.context import Context

class PlatformContextMiddleware(MiddlewareMixin):
    def process_request(self, request):
        # Extract context info
        # Strategy:
        # 1. Tenant: Header X-Tenant-ID or 'default'
        # 2. User: request.user.id (as str) if authenticated, else 'anonymous'
        # 3. Request ID: Header X-Request-ID or generate one?
        #    Actually context.py allows optional request_id.
        
        tenant_id = request.headers.get("X-Tenant-ID", "default")
        
        user_id = "anonymous"
        if hasattr(request, "user") and request.user.is_authenticated:
            user_id = str(request.user.id)
            
        roles = []
        # If user has groups or roles, map them?
        # For now, empty list is safe.
        
        request_id = request.headers.get("X-Request-ID")
        schema_name = request.headers.get("X-Platform-Schema", "test")
        
        # Set Context
        # We need to store the token to reset it later?
        # MiddlewareMixin process_response might be too late/early for contextvars 
        # if using async, but for sync django it's fine.
        # However, it's safer to use the context manager if we wrap the view, 
        # but Middleware process_request is separate from process_response.
        # Context.set returns a token. We should store it on request common practice.
        
        token = Context.set(
            tenant_id=tenant_id,
            user_id=user_id,
            roles=roles,
            request_id=request_id,
            source="django-http",
            schema_name=schema_name
        )
        request._platform_context_token = token

    def process_response(self, request, response):
        token = getattr(request, "_platform_context_token", None)
        if token:
            Context.reset(token)
        return response
