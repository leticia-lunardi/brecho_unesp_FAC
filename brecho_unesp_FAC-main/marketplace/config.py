"""Configuração: conexão com MongoDB e constantes do domínio."""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# Procura o .env sempre na raiz do projeto, ao lado do app.py
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)

def _configuracao(nome):
    valor = os.getenv(nome)
    if not valor:
        try:
            valor = st.secrets.get(nome)
        except Exception:
            valor = None
    return valor.strip().strip('"').strip("'") if valor else None

# MongoDB Connection String (MongoDB Atlas ou Local)
# Exemplo: mongodb+srv://usuario:senha@cluster0.mongodb.net/brecho_unesp?retryWrites=true&w=majority
# Ou local: mongodb://localhost:27017/brecho_unesp
MONGO_URI = _configuracao("MONGO_URI") or _configuracao("MONGODB_URI") or "mongodb://localhost:27017/brecho_unesp"
MONGO_DB_NAME = _configuracao("MONGO_DB_NAME") or "brecho_unesp"

# Supabase Storage: envio das fotos dos anúncios
SUPABASE_URL = (_configuracao("SUPABASE_URL") or "").rstrip("/") or None
SUPABASE_SERVICE_KEY = _configuracao("SUPABASE_SERVICE_KEY")
SUPABASE_BUCKET = "fotos-anuncios"

# Banner da capa da loja
BANNER_CAPA = "static/banner_capa.mp4"

ESTADOS = ["Novo", "Quase Novo", "Usado", "Razoável", "Com avarias"]
TIPOS = ["Venda", "Empréstimo"]
METODOS_PAGAMENTO = ["Pix", "Boleto", "Crédito", "Débito"]
METODOS_ENTREGA = ["Retirada em mãos", "Correios", "Transportadora"]

COLECOES_ESPERADAS = [
    "usuarios", "categorias", "anuncios", "transacoes", "mensagens"
]
