import os
from django.http import HttpResponse


DEFAULT_ALLOWED_ORIGINS = {
    "http://13.54.198.229:8069",
    "http://52.63.120.227",
    "http://13.210.120.80:8000",
    "http://52.63.128.244",
    "http://32.237.64.17:8080",
    "http://localhost:8069",
    "http://localhost:8080",
}


class ErpCorsMiddleware:
    """Allow cross-origin browser fetch/axios calls to /api/ endpoints (e.g. Odoo POS)."""

    def __init__(self, get_response):
        self.get_response = get_response
        extra = os.environ.get("CORS_ALLOWED_ORIGINS", "")
        self.allowed_origins = set(DEFAULT_ALLOWED_ORIGINS)
        for origin in extra.split(","):
            cleaned = origin.strip().rstrip("/")
            if cleaned:
                self.allowed_origins.add(cleaned)

    def __call__(self, request):
        if not request.path.startswith("/api/"):
            return self.get_response(request)

        origin = request.headers.get("Origin", "").rstrip("/")
        if request.method == "OPTIONS":
            response = HttpResponse(status=200)
        else:
            response = self.get_response(request)

        if origin in self.allowed_origins:
            response["Access-Control-Allow-Origin"] = origin
            response["Vary"] = "Origin"
        else:
            response["Access-Control-Allow-Origin"] = "*"

        response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response["Access-Control-Allow-Headers"] = (
            "Authorization, Content-Type, Accept, Origin, X-Requested-With"
        )
        response["Access-Control-Max-Age"] = "86400"
        return response
