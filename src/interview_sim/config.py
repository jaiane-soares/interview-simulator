"""Configuração via variáveis de ambiente / arquivo .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    interviewer_model: str = "claude-sonnet-5-5"
    evaluator_model: str = "claude-sonnet-5-5"
    planner_model: str = "claude-sonnet-5-5"
    coach_model: str = "claude-sonnet-5-5"


def get_settings() -> Settings:
    return Settings()
