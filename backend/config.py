from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # GCP
    GOOGLE_API_KEY: str = ""
    GCP_PROJECT_ID: str = "enterprise-rag"
    GCP_REGION: str = "us-central1"

    # AlloyDB
    ALLOYDB_HOST: str = "localhost"
    ALLOYDB_PORT: int = 5432
    ALLOYDB_DB: str = "ragdb"
    ALLOYDB_USER: str = "postgres"
    ALLOYDB_PASSWORD: str = ""

    # Auth
    JWT_SECRET_KEY: str = "changeme"
    ADMIN_PASSWORD: str = "changeme"

    # LLM
    DEFAULT_LLM: str = "gemini"
    FALLBACK_LLM: str = "anthropic"
    ANTHROPIC_API_KEY: str = ""

    # Safety
    MAX_INPUT_TOKENS: int = 8000
    INJECTION_THRESHOLD: float = 0.85

    class Config:
        env_file = ".env"

settings = Settings()
