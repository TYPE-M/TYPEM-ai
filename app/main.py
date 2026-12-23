import logging

from fastapi import FastAPI

from app.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        Settings()  # 값이 비어 있으면 서버를 켜지 않는다.

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # httpx의 INFO 로그에는 계정 ID가 든 주소가 찍힌다.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    app = FastAPI(title="TYPE:M AI 서버")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
