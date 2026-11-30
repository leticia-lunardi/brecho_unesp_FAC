"""Consultas de diagnóstico: onde o app está conectado e quais coleções enxerga."""
from urllib.parse import urlparse

from ..config import MONGO_URI, MONGO_DB_NAME
from ..db import get_db, query_df


def info_conexao():
    db = get_db()
    # Em conexões srv ou padrão, extrai host
    parsed = urlparse(MONGO_URI)
    host = parsed.hostname or "localhost"
    
    return {
        "banco": MONGO_DB_NAME,
        "usuario": parsed.username or "mongodb",
        "esquema": "NoSQL / MongoDB Collections",
        "host": host
    }


def listar_tabelas():
    """Lista as coleções existentes no banco de dados MongoDB."""
    db = get_db()
    cols = db.list_collection_names()
    docs = [{"esquema": "mongodb", "tabela": c} for c in sorted(cols) if not c.startswith("system.")]
    return query_df(docs)
