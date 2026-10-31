from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.vectorstore.qdrant_store import ping

app = FastAPI(title="RAG Lab", version="0.1.0")


@app.get("/health")
def health():
    """Saúde da API e da dependência Qdrant.

    - Tudo ok  -> HTTP 200 {"status":"ok","dependencies":{"qdrant":"ok"}}
    - Qdrant   -> HTTP 503 {"status":"degraded",
      fora          "dependencies":{"qdrant":"unavailable"}}
    """
    if ping():
        return {"status": "ok", "dependencies": {"qdrant": "ok"}}

    return JSONResponse(
        status_code=503,
        content={"status": "degraded", "dependencies": {"qdrant": "unavailable"}},
    )
