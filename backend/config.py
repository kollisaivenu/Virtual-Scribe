from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/virtual_scribe"

    # Anthropic
    anthropic_api_key: str = ""

    # S3 / MinIO
    s3_endpoint: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "virtual-scribe"

    # Exam defaults
    max_llm_context_messages: int = 20

    class Config:
        env_file = ".env"


settings = Settings()
