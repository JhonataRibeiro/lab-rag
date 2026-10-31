from qdrant_client import QdrantClient

from app.config import settings


def ping() -> bool:
    """Checa a conectividade real com o Qdrant.

    Faz uma chamada leve (listar coleções). Retorna True se o Qdrant
    respondeu; False em qualquer falha (indisponível, timeout, erro de rede).
    Nunca lança exceção — o /health decide o HTTP a partir do booleano.
    """
    client = QdrantClient(url=settings.qdrant_url, timeout=settings.qdrant_timeout)
    try:
        client.get_collections()
        return True
    except Exception:
        return False
    finally:
        client.close()
