from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração lida de variáveis de ambiente (e do arquivo .env)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # URL do Qdrant local. Mantida em 127.0.0.1 por privacidade.
    qdrant_url: str = "http://127.0.0.1:6333"
    # Timeout (segundos) da checagem de saúde — curto para distinguir
    # "indisponível" (recusa rápida) de "lento" (timeout) no experimento.
    qdrant_timeout: float = 2.0


settings = Settings()
