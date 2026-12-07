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

    # Modelo de embeddings multilíngue local (FastEmbed/ONNX, CPU). 384 dims,
    # vetores normalizados, sem prefixos de query/passagem. Ver ADR 0002.
    # A dimensão fica "gravada em pedra" para a coleção do Qdrant (Sessão 05).
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # Coleção do Qdrant onde os chunks são indexados (Sessão 05).
    qdrant_collection: str = "rag_chunks"


settings = Settings()
