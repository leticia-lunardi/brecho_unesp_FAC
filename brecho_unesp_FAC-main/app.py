"""Ponto de entrada do Streamlit: configuração da página, menu lateral e navegação."""
# Tratamento de resiliência para leitura de segredos
import streamlit.runtime.secrets as _s
_orig_parse = _s.Secrets._parse_file_path
def _safe_parse(self, file_path):
    try:
        return _orig_parse(self, file_path)
    except PermissionError:
        return {}, False
_s.Secrets._parse_file_path = _safe_parse

import streamlit as st

from marketplace.config import MONGO_URI, ENV_PATH
from marketplace.erros import ErroAplicacao, TabelaAusente, ConexaoFalhou
from marketplace.estilo import aplicar_estilo, sol_svg
from marketplace.menu import menu
from marketplace.navegacao import registrar
from marketplace.paginas.diagnostico import diagnostico_tabelas
from marketplace.rotas import criar_paginas

paginas = criar_paginas()
registrar(paginas)
atual = st.navigation(list(paginas.values()), position="hidden")

# Depois de st.navigation, que trocaria o título da aba pelo nome da página
st.set_page_config(page_title="Brechó da Unesp", page_icon=sol_svg(64), layout="wide")
aplicar_estilo()

if not MONGO_URI:
    st.error("Dados de conexão com o MongoDB não encontrados (MONGO_URI ou MONGODB_URI).")
    st.markdown(
        f"""
**O que verificar:**
1. Existe um arquivo chamado exatamente `.env` nesta pasta?
   `{ENV_PATH.parent}` → arquivo `.env` encontrado: **{"sim" if ENV_PATH.exists() else "NÃO"}**
2. Dentro dele há `MONGO_URI=mongodb+srv://usuario:senha@cluster0.mongodb.net/brecho_unesp`
   (sem espaços em volta do `=`).
3. Depois de salvar o arquivo, pare o Streamlit (Ctrl+C) e rode `streamlit run app.py` de novo.

Publicado no Streamlit Cloud? Defina `MONGO_URI` em *Settings → Secrets*.
"""
    )
    st.stop()

try:
    menu(next(nome for nome, p in paginas.items() if p.url_path == atual.url_path))
    atual.run()
except (TabelaAusente, ConexaoFalhou):
    diagnostico_tabelas()
except ErroAplicacao as e:
    st.error(str(e))
