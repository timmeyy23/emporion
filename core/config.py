from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Emporion"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+asyncpg://emporion:emporion@localhost:5432/emporion"
    database_pool_size: int = 10
    database_max_overflow: int = 20

    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    anthropic_api_key: str = ""

    mcp_host: str = "0.0.0.0"
    mcp_port: int = 8001


settings = Settings()
