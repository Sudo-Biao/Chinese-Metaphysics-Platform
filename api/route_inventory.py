"""Enumerate effective HTTP routes, including private console routes.

FastAPI 0.137+ retains included routers as a tree. Its public context iterator
preserves include-time prefixes; treating app.routes as flat silently undercounts
interfaces and can make security checks skip the whole application.
"""


def http_routes(app):
    try:
        from fastapi.routing import iter_route_contexts
    except ImportError:  # Compatibility with existing pre-0.137 test environments.
        candidates = app.routes
    else:
        candidates = iter_route_contexts(app.routes)
    for route in candidates:
        if getattr(route, 'methods', None) and getattr(route, 'path', None):
            yield route
