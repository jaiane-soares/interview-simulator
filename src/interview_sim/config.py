"""Configuração via variáveis de ambiente / arquivo .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ollama_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434/api"
    interviewer_model: str = "qwen2.5:7b"
    evaluator_model: str = "qwen2.5:7b"
    planner_model: str = "qwen2.5:7b"
    coach_model: str = "qwen2.5:7b"


def get_settings() -> Settings:
    return Settings()
