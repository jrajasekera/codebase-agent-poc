from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = "postgresql+psycopg://app:change-me@postgres:5432/codebase_agent"
    cors_allow_origins: str = "http://localhost:3000"

    rag_provider: str = "mock"
    rag_api_base_url: str = "http://host.docker.internal:9000"

    llm_provider: str = "openai"  # "openai", "google", or any OpenAI-compatible
    openai_api_key: str = ""
    openai_base_url: str | None = None
    openai_model: str = "gpt-4.1"

    langfuse_secret_key: str = ""
    langfuse_public_key: str = ""
    langfuse_base_url: str = "https://us.cloud.langfuse.com"

    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "codebase-agent-poc"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
