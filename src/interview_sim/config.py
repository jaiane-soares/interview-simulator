"""Configuração via variáveis de ambiente / arquivo .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gemini_api_key: str = ""
    interviewer_model: str = "gemini-3.8-flash"
    evaluator_model: str = "gemini-3.8-flash"
    planner_model: str = "gemini-3.8-flash"
    coach_model: str = "gemini-3.8-flash"


def get_settings() -> Settings:
    return Settings()
