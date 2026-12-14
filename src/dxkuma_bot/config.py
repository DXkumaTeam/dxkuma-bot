from __future__ import annotations

import orjson
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 8080
    log_level: str = "INFO"
    command_start: str = "迪拉熊,dlx,/"
    version: str = "26.49.0"
    resources_dir: str = "resources"

    qq_is_sandbox: bool = False
    qq_bots_json: str = Field("[]", validation_alias="QQ_BOTS")

    sqlalchemy_database_url: str = "sqlite+aiosqlite:///./dxkuma.db"

    render_base_url: str = "http://127.0.0.1:5001"
    render_key: str = ""
    render_timeout: float = 3.0
    render_timeout_still: float = 30.0
    render_timeout_animation: float = 180.0
    render_cache_ttl: int = 600
    use_platform_media: bool = True

    lemonkuma_base_url: str = "http://127.0.0.1:5015"
    lemonkuma_client_id: str = ""
    lemonkuma_client_secret: str = ""
    lemonkuma_scopes: str = "profile.read records.read records.write"

    fernet_key: str = ""
    hash_salt: str = "dxkuma"
    payload_hmac_key: str = "change-me"
    bootstrap_token_file: str = "./bootstrap_token.txt"

    lxns_dev_token: str = ""
    df_chart_stats_url: str = (
        "https://www.diving-fish.com/api/maimaidxprober/chart_stats"
    )

    timezone: str = "Asia/Shanghai"

    @property
    def command_start_set(self) -> set[str]:
        raw = self.command_start.strip()
        if raw.startswith("["):
            return set(orjson.loads(raw))
        return {s for s in raw.split(",") if s}

    def qq_bots(self) -> list[dict]:
        return orjson.loads(self.qq_bots_json)


settings = Settings()
