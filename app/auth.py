"""Spring 서버만 호출할 수 있도록 X-API-Key를 검사한다."""

import secrets

from fastapi.security import APIKeyHeader

HEADER = "X-API-Key"

# API 문서에 인증 헤더를 표시하는 용도다. 실제 검사는 main.py의 미들웨어가 본문을 읽기 전에 한다.
api_key_docs = APIKeyHeader(name=HEADER, auto_error=False)


def is_valid_key(given: str | None, expected: str) -> bool:
    # compare_digest는 한글 같은 문자가 든 str을 받지 못해 bytes로 바꾼다.
    return secrets.compare_digest((given or "").encode(), expected.encode())
