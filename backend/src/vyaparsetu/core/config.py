from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the VyaparSetu local prototype."""

    model_config = SettingsConfigDict(
        env_prefix="VYAPARSETU_",
        env_file=".env",
        extra="ignore",
    )

    env: str = "local"
    db_url: str = "sqlite:///./vyaparsetu.db"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


def get_settings() -> Settings:
    return Settings()
