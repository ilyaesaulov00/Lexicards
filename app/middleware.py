import jwt
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.database import SessionLocal
from app.models import RevokedToken
from app.security import decode_access_token

PUBLIC_PATHS = {
    "/",
    "/health",
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
    "/openapi.json",
    "/api/v1/auth/register",
    "/api/v1/auth/login",
    "/api/v1/languages",
}


class JWTAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path.rstrip("/") or "/"
        if request.method == "OPTIONS" or path in PUBLIC_PATHS:
            return await call_next(request)

        if not path.startswith("/api/v1"):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Требуется авторизация (заголовок Authorization: Bearer <token>)"},
            )

        token = auth_header.removeprefix("Bearer ").strip()
        try:
            payload = decode_access_token(token)
            user_id = int(payload["sub"])
            jti = payload["jti"]
        except jwt.ExpiredSignatureError:
            return JSONResponse(
                status_code=401, content={"detail": "Срок действия токена истёк"}
            )
        except (jwt.InvalidTokenError, ValueError, KeyError):
            return JSONResponse(
                status_code=401, content={"detail": "Невалидный токен доступа"}
            )

        with SessionLocal() as db:
            is_revoked = db.get(RevokedToken, jti) is not None

        if is_revoked:
            return JSONResponse(
                status_code=401,
                content={"detail": "Токен был отозван (выполнен выход из системы)"},
            )

        request.state.user_id = user_id
        request.state.token_payload = payload
        return await call_next(request)
