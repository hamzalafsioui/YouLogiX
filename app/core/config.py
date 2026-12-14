from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigFDict

class Settings(BaseSettings):
    model_config = SettingsConfigFDict(
        env_file=".env",env_file_encoding="utf-8",extra="ignore"
    )

    app_name:str = "YouLogiX"
    database_url:str
    llm_api_url:str = ""
    llms_api_key:str = ""
    llm_timeout_seconds:float=20.0
    log_level:str="INFO"


@lru_cache
def get_settings()->Settings:
    return Settings()