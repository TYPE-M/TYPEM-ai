"""환경 변수(.env)에서 설정을 읽는다."""

from typing import Annotated

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

Required = Annotated[str, Field(min_length=1)]
RequiredSecret = Annotated[SecretStr, Field(min_length=1)]


class CloudflareSettings(BaseSettings):
    # 설정이 잘못됐을 때 에러 메시지에 키가 찍히지 않도록 입력값을 숨긴다.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    cloudflare_account_id: Required
    cloudflare_api_token: RequiredSecret


class Settings(CloudflareSettings):
    cloudflare_model: Required
    ai_server_key: RequiredSecret
