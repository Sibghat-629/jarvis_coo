from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: Literal["development", "testing", "production"] = Field(default="development", alias="APP_ENV")
    database_url: str = Field(default="sqlite:///./jarvis.db", alias="DATABASE_URL")
    secret_key: str = Field(default="replace_me", alias="SECRET_KEY")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
