from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",env_file_encoding="utf-8",extra="ignore"
    )

    app_name:str = "YouLogiX"
    database_url:str
    jwt_secret_key:str
    jwt_algorithm:str = "HS256"
    jwt_access_token_expire_minutes:int = 30
    llm_api_url:str = ""
    llm_api_key:str = ""
    llm_model:str = "qwen2.5-1.5b-ecommerce"
    llm_timeout_seconds:float = 120.0
    llm_max_tokens:int = 120
    llm_temperature:float = 0.2
    log_level:str = "INFO"


@lru_cache
def get_settings()->Settings:
    return Settings()