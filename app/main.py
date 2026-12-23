import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.ai.cloudflare import CloudflareClient
from app.auth import HEADER, is_valid_key
from app.config import Settings
from app.generator import TIME_LIMIT_SECONDS, AIUnavailableError
from app.routes import router


def _error(status: int, code: str) -> JSONResponse:
    return JSONResponse({"code": code}, status_code=status)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    server_key = settings.ai_server_key.get_secret_value()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # httpx의 INFO 로그에는 계정 ID가 든 주소가 찍힌다.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with httpx.AsyncClient(timeout=TIME_LIMIT_SECONDS) as http:
            app.state.ai = CloudflareClient(
                http,
                settings.cloudflare_account_id,
                settings.cloudflare_api_token.get_secret_value(),
                settings.cloudflare_model,
            )
            yield

    app = FastAPI(title="TYPE:M AI 서버", lifespan=lifespan)

    @app.middleware("http")
    async def check_api_key(request: Request, call_next):
        if request.url.path.startswith("/v1/") and not is_valid_key(
            request.headers.get(HEADER), server_key
        ):
            return _error(401, "UNAUTHORIZED")
        return await call_next(request)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, error: RequestValidationError):
        # 기본 응답에는 받은 답변이 그대로 들어가므로 코드만 돌려준다.
        return _error(422, "INVALID_INPUT")

    @app.exception_handler(AIUnavailableError)
    async def ai_unavailable(request: Request, error: AIUnavailableError):
        return _error(503, "AI_UNAVAILABLE")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(router)
    return app
