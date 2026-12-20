"""Configuração via variáveis de ambiente / arquivo .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ollama_api_key: str = ""
    ollama_base_url: str = "https://ollama.com/api"
    interviewer_model: str = "gemma4:31b"
    evaluator_model: str = "gemma4:31b"
    planner_model: str = "gemma4:31b"
    coach_model: str = "gemma4:31b"


def get_settings() -> Settings:
    return Settings()
