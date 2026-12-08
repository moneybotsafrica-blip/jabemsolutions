"""Serve a plain "temporarily offline" page for the custom domain while it is switched off.

This runs before Django's own host check. Without it, a refused host raises
DisallowedHost, and with DEBUG on Django answers with its technical error page,
which shows settings and request details to the visitor.
"""
from django.conf import settings
from django.http import HttpResponse

OFFLINE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Temporarily offline</title>
<style>
  html, body { height: 100%; margin: 0; }
  body { display: flex; align-items: center; justify-content: center; padding: 24px; box-sizing: border-box;
         font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background: #f4f7ff; color: #0f172a; }
  main { max-width: 440px; text-align: center; }
  h1 { font-size: 1.6rem; margin: 0 0 0.6rem; }
  p { margin: 0; color: #5b6478; line-height: 1.6; }
</style>
</head>
<body>
<main>
  <h1>We&rsquo;ll be back soon</h1>
  <p>This website is temporarily offline. Please check back later.</p>
</main>
</body>
</html>
"""


class DomainOfflineMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(settings, "CUSTOM_DOMAIN_ONLINE", True):
            host = request.META.get("HTTP_HOST", "").split(":")[0].strip().lower().rstrip(".")
            if host in settings.CUSTOM_DOMAINS:
                response = HttpResponse(OFFLINE_HTML, status=503)
                # 503 + Retry-After tells search engines the outage is temporary.
                response["Retry-After"] = "86400"
                response["Cache-Control"] = "no-store"
                return response
        return self.get_response(request)
