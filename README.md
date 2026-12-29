# TYPEM-ai

전공 추천 서비스 TYPE:M의 AI 서버입니다. 전공 검사에 필요한 문항과 추천 이유를 Cloudflare Workers AI로 만듭니다. Spring 서버(TYPEM-server)만 호출합니다.

## 실행

Python 3.14가 필요합니다. `.env.example`을 `.env`로 복사하고 값을 채웁니다.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:create_app --factory --reload
```

API 문서는 http://localhost:8000/docs 에서 볼 수 있습니다.

Docker로 실행할 때:

```bash
docker build -t typem-ai .
docker run --env-file .env -p 8000:8000 --memory 128m typem-ai
```

## 환경 변수

| 이름 | 설명 |
|---|---|
| `CLOUDFLARE_ACCOUNT_ID` | Cloudflare 계정 ID |
| `CLOUDFLARE_API_TOKEN` | API 토큰. `Workers AI - Read`와 `Workers AI - Edit` 권한이 필요합니다 |
| `CLOUDFLARE_MODEL` | 모델 ID. 예: `@cf/google/gemma-4-26b-a4b-it` |
| `AI_SERVER_KEY` | Spring 서버와 함께 쓰는 긴 랜덤 문자열 |

하나라도 비어 있으면 서버가 켜지지 않습니다. `.env`는 커밋하지 않습니다.

`AI_SERVER_KEY`는 이렇게 만들 수 있습니다.

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## API

`/v1`은 `X-API-Key` 헤더가 필요합니다. `answer`는 1(전혀 아니다)~5(매우 그렇다)입니다.

### GET /health

```json
{ "status": "ok" }
```

### POST /v1/questions

전공 하나에 대한 새 문항을 1개 만듭니다.

```json
{
  "major": { "id": "frontend", "name": "프론트엔드", "description": "사용자가 직접 만나는 웹 화면을 만듭니다." },
  "answers": [
    { "majorName": null, "text": "나는 여러 분야를 두루 경험해 보고 싶다.", "answer": 4 },
    { "majorName": "프론트엔드", "text": "나는 만든 결과가 눈앞에 바로 보이는 작업이 좋다.", "answer": 5 }
  ],
  "askedTexts": ["나는 만든 결과가 눈앞에 바로 보이는 작업이 좋다."]
}
```

```json
{ "text": "나는 버튼을 눌렀을 때 화면이 바뀌는 것을 보면 즐겁다." }
```

- `majorName`이 `null`이면 성향 문항의 답변입니다. 필드 자체는 빼면 안 됩니다.
- `rivalMajor`는 선택 필드입니다. 점수가 비슷한 전공을 `major`와 같은 형식으로 넣으면, `major`에는 높은 점수를 주고 `rivalMajor`에는 낮은 점수를 줄 문항을 만듭니다. 빼거나 `null`이면 `major`만 보고 만듭니다.
- 전공마다 만드는 결과물, 다루는 물건, 하는 행동을 `app/clues.py`의 단서표에 적어 두고, 아직 묻지 않은 단서를 골라 문항에 드러나게 합니다. `rivalMajor`가 있으면 그 전공의 단서는 피합니다.
- 단서는 `major.id`로 찾고, 없으면 `major.name`으로 찾습니다. 단서표에 없는 전공은 `description`만 보고 만듭니다. 전공을 추가하면 단서표에도 넣습니다.
- "나는 혼자 공부하는 것이 좋다."처럼 성격만 묻는 문장은 거절하고 다시 만듭니다.
- `answers`와 `askedTexts`는 빈 배열도 되고, 각각 최대 50개입니다. `text`는 255자까지입니다.

### POST /v1/reasons

1위 전공의 추천 이유를 만듭니다. 요청은 위에서 `askedTexts`를 뺀 형식이고 `answers`가 1개 이상 필요합니다.

```json
{ "reason": "만든 결과가 눈앞에 바로 보이는 작업이 좋다고 답했어요. 그래서 프론트엔드가 잘 어울려요." }
```

- 1위 전공 문항과 성향 문항 중 4점 이상인 답변만 AI에 근거로 보냅니다.
- 1위 전공 문항에 4점 이상 답변이 없으면 AI를 부르지 않고 503을 줍니다.
- `answers`의 `majorName`은 `major.name`과 글자가 같아야 같은 전공으로 봅니다.

### 에러

| 상태 | 응답 | 상황 |
|---|---|---|
| 401 | `{ "code": "UNAUTHORIZED" }` | 키가 없거나 다름 |
| 422 | `{ "code": "INVALID_INPUT" }` | 형식에 맞지 않거나 정해지지 않은 필드가 있음 |
| 503 | `{ "code": "AI_UNAVAILABLE" }` | AI 실패, 시간 초과, 무료 사용량 초과, 다시 만든 문장도 규칙에 어긋남 |

503이면 Spring 서버가 기본 문항과 기본 추천 이유를 씁니다. AI 서버는 최대 6초가 걸리므로 Spring 서버의 타임아웃은 7초 정도로 잡습니다.

## 테스트

```bash
pytest
ruff check . && ruff format --check .
```

AI를 가짜로 바꿔 테스트하므로 키가 필요 없고 사용량을 쓰지 않습니다.

## 배포

`main`에 머지되면 GitHub Actions가 테스트한 뒤 이미지를 `ghcr.io/type-m/typem-ai:latest`에 올립니다. 서버에서 켜는 일은 TYPEM-server의 배포가 합니다. 새 이미지를 적용하려면 TYPEM-server의 Deploy를 다시 실행합니다. 환경 변수는 VM의 `~/typem/.env`에 넣습니다.

## 모델 비교

`.env`의 `CLOUDFLARE_ACCOUNT_ID`와 `CLOUDFLARE_API_TOKEN`을 채우고 실행합니다. 모델 3개로 문항 5개와 추천 이유 2개씩을 만들어 표로 보여 줍니다. 실제 AI를 호출하므로 무료 사용량을 씁니다.

```bash
python -m scripts.compare_models
```

결과는 `compare-result.md`에도 저장됩니다. 비교할 모델은 `scripts/compare_models.py`의 `MODELS`에서 바꿉니다.

## 다른 AI로 바꾸기

`app/ai/base.py`의 `AIClient`를 구현하고 `app/main.py`에서 `CloudflareClient` 대신 넣습니다. 새 AI의 키는 `app/config.py`에 추가합니다.
