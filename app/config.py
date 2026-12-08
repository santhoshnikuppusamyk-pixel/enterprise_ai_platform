from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):

    app_name: str = "enterprise-ai-platform"

    app_env: str = "local"

    database_url: str

    db_pool_size: int = 5

    db_max_overflow: int = 10

    db_pool_recycle_seconds: int = 1800

    mongodb_url: str

    mongodb_database: str = "platform_docs"

    redis_url: str

    qdrant_url: str

    ollama_url: str = "http://host.docker.internal:11434"

    ollama_model: str = "llama3.2:1b"

    jwt_secret: str

    jwt_algorithm: str = "HS256"

    access_token_minutes: int = 30

    connector_encryption_key: str = ""

    # Salesforce OAuth

    salesforce_client_id: str = ""

    salesforce_client_secret: str = ""

    salesforce_redirect_uri: str = "http://localhost:8000/connectors/salesforce/callback"

    salesforce_login_url: str = "https://login.salesforce.com"

    model_config = SettingsConfigDict(

        env_file=".env",

        extra="ignore",

    )

settings = Settings()

