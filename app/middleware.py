import jwt
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.database import SessionLocal
from app.models import RevokedToken
from app.security import decode_access_token

PUBLIC_API_PATHS = {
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
        request.state.user_id = None
        request.state.token_payload = None

        # Достаём токен либо из заголовка Authorization, либо из Cookie (для HTML-форм)
        token = None
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.removeprefix("Bearer ").strip()
        elif "access_token" in request.cookies:
            token = request.cookies.get("access_token")

        is_api = path.startswith("/api/v1")

        # Для публичных API-эндпоинтов и статики токен не проверяем
        if request.method == "OPTIONS" or path in PUBLIC_API_PATHS or path.startswith("/static"):
            return await call_next(request)

        # Если токен есть — валидируем его и записываем user_id в request.state
        if token:
            try:
                payload = decode_access_token(token)
                user_id = int(payload["sub"])
                jti = payload["jti"]

                with SessionLocal() as db:
                    is_revoked = db.get(RevokedToken, jti) is not None

                if not is_revoked:
                    request.state.user_id = user_id
                    request.state.token_payload = payload
                elif is_api:
                    return JSONResponse(
                        status_code=401,
                        content={"detail": "Токен был отозван (выполнен выход из системы)"},
                    )
            except jwt.ExpiredSignatureError:
                if is_api:
                    return JSONResponse(status_code=401, content={"detail": "Срок действия токена истёк"})
            except (jwt.InvalidTokenError, ValueError, KeyError):
                if is_api:
                    return JSONResponse(status_code=401, content={"detail": "Невалидный токен доступа"})

        # Защищённые API-маршруты требуют обязательной авторизации
        if is_api and request.state.user_id is None:
            return JSONResponse(
                status_code=401,
                content={"detail": "Требуется авторизация (заголовок Authorization: Bearer <token>)"},
            )

        return await call_next(request)
