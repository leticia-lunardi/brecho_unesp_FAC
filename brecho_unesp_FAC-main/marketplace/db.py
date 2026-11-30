"""Acesso ao banco NoSQL MongoDB: cliente, coleções e utilitários."""
from contextlib import contextmanager
import pandas as pd
from pymongo import MongoClient
from pymongo.errors import PyMongoError, ConnectionFailure, ServerSelectionTimeoutError

from .config import MONGO_URI, MONGO_DB_NAME
from .erros import ConexaoFalhou, ErroBanco, TabelaAusente

_client = None

def get_client():
    global _client
    if _client is None:
        # Se MONGO_URI for 'mock' ou se configurado para modo demo
        if MONGO_URI.lower() in ("mock", "memory", "demo"):
            import mongomock
            _client = mongomock.MongoClient()
            mock_db = _client[MONGO_DB_NAME]
            # Inicializa dados automaticamente no mock
            try:
                from seed_mongo import popular_banco
                popular_banco(mock_db)
            except Exception:
                pass
            return _client

        try:
            _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        except Exception as e:
            raise ConexaoFalhou(f"Não foi possível inicializar o cliente MongoDB: {e}") from e
    return _client

def get_db():
    client = get_client()
    return client[MONGO_DB_NAME]

@contextmanager
def traduzir_erros():
    """Converte erros do PyMongo nos erros da aplicação."""
    try:
        yield
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        raise ConexaoFalhou("Não foi possível conectar ao MongoDB. Verifique a MONGO_URI.") from e
    except PyMongoError as e:
        raise ErroBanco(f"Erro no banco de dados MongoDB: {e}") from e

def query_df(pipeline_ou_cursor, col_name=None):
    """Auxiliar para converter cursores MongoDB ou pipelines de agregação em DataFrame pandas."""
    with traduzir_erros():
        db = get_db()
        if isinstance(pipeline_ou_cursor, list) and col_name:
            docs = list(db[col_name].aggregate(pipeline_ou_cursor))
        elif hasattr(pipeline_ou_cursor, "__iter__"):
            docs = list(pipeline_ou_cursor)
        else:
            docs = []
        if not docs:
            return pd.DataFrame()
        # Remove _id para visualização tabular se estiver presente
        for d in docs:
            if "_id" in d:
                d["_id"] = str(d["_id"])
        return pd.DataFrame(docs)

def proximo_id(sequencia_nome):
    """Gera sequencial simples auto-incremental via coleção counters para manter compatibilidade."""
    with traduzir_erros():
        db = get_db()
        ret = db.counters.find_one_and_update(
            {"_id": sequencia_nome},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=True
        )
        return ret["seq"]
