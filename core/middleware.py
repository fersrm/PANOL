"""Evita almacenar HTML y respuestas privadas servidas por Django."""

from urllib.parse import urlsplit

from django.conf import settings
from django.utils.cache import add_never_cache_headers, patch_vary_headers


class PrivateResponseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.sensitive_prefixes = settings.PRIVATE_RESPONSE_SENSITIVE_PREFIXES
        static_path = urlsplit(settings.STATIC_URL).path.rstrip("/")
        self.static_prefix = f"{static_path}/" if static_path else ""

    def __call__(self, request):
        response = self.get_response(request)
        content_type = response.get("Content-Type", "").split(";", 1)[0]
        html = content_type.strip().lower() in {"text/html", "application/xhtml+xml"}
        nonce_used = bool(getattr(request, "csp_nonce", False))
        path = request.path_info
        sensitive = path == "/" or any(
            path == prefix.rstrip("/") or path.startswith(prefix)
            for prefix in self.sensitive_prefixes
        )
        public_static = (
            self.static_prefix
            and path.startswith(self.static_prefix)
            and response.status_code in (200, 206, 304)
            and not html
            and not nonce_used
            and not sensitive
        )
        if public_static:
            return response

        if html or sensitive or nonce_used or getattr(
            getattr(request, "user", None), "is_authenticated", False
        ):
            # No conservar public, s-maxage ni immutable de capas interiores.
            del response["Cache-Control"]
            del response["Expires"]
            add_never_cache_headers(response)
            patch_vary_headers(response, ("Cookie",))
        return response
