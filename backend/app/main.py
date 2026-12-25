from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from urllib.parse import urlsplit

from . import api, auth
from .config import settings
from .db import engine
from .provider import ProviderError

MAX_BODY = 64 * 1024


class Boundary:
    def __init__(self, app, origin, secure):
        self.app = app
        self.origin = origin.encode()
        self.secure = secure

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_safe(message):
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                headers.extend([
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"permissions-policy", b"microphone=(self), camera=(), geolocation=()"),
                    (b"content-security-policy", b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                     b"img-src 'self' data:; font-src 'self'; connect-src 'self'; worker-src 'self'; "
                     b"frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),
                ])
                if scope["path"].startswith("/api/"):
                    headers.append((b"cache-control", b"no-store"))
                if self.secure:
                    headers.append((b"strict-transport-security", b"max-age=31536000"))
            await send(message)

        if scope["method"] not in {"GET", "HEAD", "OPTIONS"}:
            headers = dict(scope["headers"])
            if headers.get(b"origin") != self.origin:
                await JSONResponse({"detail": "origin_not_allowed"}, status_code=403)(scope, receive, send_safe)
                return
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                body.extend(message.get("body", b""))
                if len(body) > MAX_BODY:
                    await JSONResponse({"detail": "request_too_large"}, status_code=413)(scope, receive, send_safe)
                    return
                if not message.get("more_body"):
                    break
            if body and headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                await JSONResponse({"detail": "json_required"}, status_code=415)(scope, receive, send_safe)
                return

            async def buffered():
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            await self.app(scope, buffered, send_safe)
            return
        await self.app(scope, receive, send_safe)


def create_app():
    config = settings()
    app = FastAPI(title="UdyamSetu AI", docs_url=None, redoc_url=None, openapi_url=None)
    hosts = [urlsplit(config.app_origin).hostname]
    if config.app_env != "production":
        hosts = ["localhost", "127.0.0.1", "[::1]"]
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    app.add_middleware(Boundary, origin=config.app_origin, secure=config.secure_cookie)
    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(api.router, prefix="/api/v1")

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, error):
        issues = [{"field": ".".join(str(part) for part in item["loc"]), "category": item["type"]}
                  for item in error.errors()]
        return JSONResponse({"detail": "invalid_input", "issues": issues}, status_code=422)

    @app.exception_handler(ProviderError)
    async def provider_error(_request, error):
        headers = {"Retry-After": "60"} if error.status == 429 else None
        return JSONResponse({"detail": error.category}, status_code=error.status, headers=headers)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_request, _error):
        return JSONResponse({"detail": "storage_unavailable"}, status_code=503)

    @app.get("/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready():
        try:
            with engine().connect() as connection:
                installed = connection.scalar(text(
                    "SELECT EXISTS (SELECT FROM pg_extension WHERE extname = 'vector') "
                    "AND to_regclass('users') IS NOT NULL AND to_regclass('checkpoints') IS NOT NULL"
                ))
        except SQLAlchemyError:
            installed = False
        if not installed:
            raise HTTPException(503, "storage_unavailable")
        return {"status": "ready"}

    @app.get("/api/v1/capabilities")
    def capabilities():
        return {"ai_configured": config.ai_enabled}

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def frontend(path: str):
        if path.split("/", 1)[0] in {"api", "health"}:
            raise HTTPException(404, "route_not_found")
        root = config.app_static.resolve()
        asset = (root / path).resolve()
        if not asset.is_relative_to(root):
            raise HTTPException(404, "route_not_found")
        if asset.is_file():
            cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
            return FileResponse(asset, headers={"Cache-Control": cache})
        if path and (Path(path).suffix or path.startswith("assets/")):
            raise HTTPException(404, "asset_not_found")
        index = root / "index.html"
        if not index.is_file():
            raise HTTPException(503, "frontend_build_required")
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
