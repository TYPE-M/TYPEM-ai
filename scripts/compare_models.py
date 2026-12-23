"""모델별로 문항 5개와 추천 이유 2개를 만들어 문장, 시간, 사용량을 비교한다.

실행: python -m scripts.compare_models
실제 AI를 호출하므로 무료 사용량을 쓴다. 답변은 모두 지어낸 예시다.
결과는 화면과 compare-result.md에 남는다.
"""

import asyncio
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx

from app import prompts, validators
from app.ai.base import AIClient, AIError, Prompt
from app.ai.cloudflare import CloudflareClient
from app.config import CloudflareSettings
from app.generator import TIME_LIMIT_SECONDS
from app.schemas import QuestionRequest, ReasonRequest

DAILY_FREE_NEURONS = 10_000
# 100만 토큰당 Neurons (입력, 출력)
# https://developers.cloudflare.com/workers-ai/platform/pricing/
MODELS = {
    "@cf/google/gemma-4-26b-a4b-it": (9091, 27273),
    "@cf/zai-org/glm-4.7-flash": (5500, 36400),
    "@cf/ibm-granite/granite-4.0-h-micro": (1542, 10158),
}

MAJORS = {
    "frontend": ("프론트엔드", "사용자가 직접 만나는 웹 화면과 상호작용을 만듭니다."),
    "backend": ("백엔드", "서비스의 데이터와 업무 규칙을 설계하고 구현합니다."),
    "game": ("게임 개발", "사람들이 즐기는 게임을 만들어냅니다."),
    "ai": ("AI", "데이터에서 패턴을 찾고 예측이나 분류를 실험합니다."),
    "security": ("사이버 보안", "시스템의 취약점을 이해하고 위협을 분석·방어합니다."),
}
ANSWERS = [
    (None, "나는 여러 친구와 역할을 나눠 하나를 함께 만드는 것이 좋다.", 4),
    (None, "나는 무엇을 만들지 처음부터 직접 정하는 것이 좋다.", 5),
    ("프론트엔드", "나는 만든 결과가 눈앞에 바로 보이는 작업이 좋다.", 5),
    ("백엔드", "나는 많은 정보를 찾기 쉽게 분류하고 정리하는 것이 좋다.", 2),
    ("게임 개발", "나는 새로운 놀이 규칙을 만들어 친구들과 해 보는 것이 좋다.", 4),
    ("AI", "나는 많은 자료에서 비슷한 점이나 규칙을 찾아내는 것이 좋다.", 3),
]


@dataclass
class Row:
    kind: str
    text: str
    verdict: str
    seconds: float
    neurons: float


def _request(major_id: str) -> dict:
    name, description = MAJORS[major_id]
    return {
        "major": {"id": major_id, "name": name, "description": description},
        "answers": [{"majorName": m, "text": t, "answer": a} for m, t, a in ANSWERS],
    }


def cases() -> list[tuple[str, Prompt, Callable[[str], str]]]:
    result = []
    for major_id in MAJORS:
        body = QuestionRequest.model_validate(
            _request(major_id) | {"askedTexts": [text for _, text, _ in ANSWERS]}
        )
        result.append(
            (
                f"문항: {body.major.name}",
                prompts.question(body),
                lambda text, body=body: validators.question(text, body),
            )
        )
    for major_id in ("frontend", "game"):
        body = ReasonRequest.model_validate(_request(major_id))
        evidence = prompts.reason_evidence(body)
        result.append(
            (
                f"이유: {body.major.name}",
                prompts.reason(body, evidence),
                lambda text, body=body, evidence=evidence: validators.reason(text, body, evidence),
            )
        )
    return result


async def run_model(ai: AIClient, prices: tuple[int, int]) -> list[Row]:
    """걸린 시간이 서로 영향을 주지 않도록 한 모델 안에서는 차례로 부른다."""
    rows = []
    for kind, prompt, validate in cases():
        started = time.perf_counter()
        try:
            completion = await ai.complete(prompt)
        except AIError as error:
            rows.append(Row(kind, "-", f"호출 실패: {error}", time.perf_counter() - started, 0))
            continue
        seconds = time.perf_counter() - started
        try:
            validate(completion.text)
            verdict = "통과"
        except validators.InvalidTextError as error:
            verdict = f"거절: {error}"
        neurons = (
            completion.input_tokens * prices[0] + completion.output_tokens * prices[1]
        ) / 1_000_000
        rows.append(Row(kind, completion.text, verdict, seconds, neurons))
    return rows


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def report(results: dict[str, list[Row]]) -> str:
    lines = [
        "| 모델 | 검사 통과 | 평균 시간 | 최대 시간 | 평균 Neurons | 하루 무료 호출 수(추정) |",
        "|---|---|---|---|---|---|",
    ]
    for model, rows in results.items():
        used = [row.neurons for row in rows if row.neurons]
        average = sum(used) / len(used) if used else 0
        seconds = [row.seconds for row in rows]
        passed = sum(row.verdict == "통과" for row in rows)
        daily = f"{DAILY_FREE_NEURONS / average:,.0f}" if average else "-"
        lines.append(
            f"| `{model}` | {passed}/{len(rows)} | {sum(seconds) / len(seconds):.2f}초"
            f" | {max(seconds):.2f}초 | {average:.2f} | {daily} |"
        )
    for model, rows in results.items():
        lines += ["", f"### {model}", "", "| 종류 | 문장 | 검사 | 시간 | Neurons |"]
        lines.append("|---|---|---|---|---|")
        lines += [
            f"| {row.kind} | {_cell(row.text)} | {row.verdict} | {row.seconds:.2f}초"
            f" | {row.neurons:.2f} |"
            for row in rows
        ]
    return "\n".join(lines) + "\n"


async def compare() -> str:
    settings = CloudflareSettings()
    token = settings.cloudflare_api_token.get_secret_value()
    async with httpx.AsyncClient(timeout=TIME_LIMIT_SECONDS) as http:
        # 모델끼리는 동시에 돌려 1분 안에 끝낸다.
        rows = await asyncio.gather(
            *(
                run_model(
                    CloudflareClient(http, settings.cloudflare_account_id, token, model), prices
                )
                for model, prices in MODELS.items()
            )
        )
    return report(dict(zip(MODELS, rows, strict=True)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    text = asyncio.run(compare())
    Path("compare-result.md").write_text(text, encoding="utf-8")
    print(text)
