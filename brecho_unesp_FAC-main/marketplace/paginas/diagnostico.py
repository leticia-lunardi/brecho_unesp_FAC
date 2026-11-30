"""Diagnóstico exibido quando não conecta ao MongoDB ou não tem as coleções."""
import streamlit as st

from ..config import COLECOES_ESPERADAS, MONGO_URI, MONGO_DB_NAME
from ..erros import ErroAplicacao, ConexaoFalhou
from ..services import diagnostico


def diagnostico_tabelas():
    st.error("Não foi possível carregar os dados do MongoDB.")
    try:
        info = diagnostico.info_conexao()
        tabs = diagnostico.listar_tabelas()
    except Exception as e:
        st.warning("⚠️ **O servidor MongoDB não está respondendo ou não foi configurado.**")
        st.markdown(
            f"""
### Como resolver:

A aplicação está tentando se conectar ao endereço padrão local:
- **URI Atual:** `{MONGO_URI}`
- **Database:** `{MONGO_DB_NAME}`

Como você não possui um serviço local do MongoDB rodando na sua máquina na porta `27017`, você tem **duas opções fáceis**:

---

#### Opção 1: Usar o MongoDB Atlas na Nuvem (Recomendado para a entrega do trabalho)
1. Crie uma conta gratuita em [mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas).
2. Crie um Cluster gratuito (M0).
3. Em **Database Access**, crie um usuário e senha (ex: `admin` e `senha123`).
4. Em **Network Access**, adicione o IP `0.0.0.0/0` (permitir de qualquer lugar).
5. Clique em **Connect** > **Drivers** (Python) e copie a connection string:
   `mongodb+srv://admin:senha123@cluster0.abcde.mongodb.net/brecho_unesp?retryWrites=true&w=majority`
6. Cole essa URI no seu arquivo `.env`:
   ```env
   MONGO_URI=mongodb+srv://admin:senha123@cluster0.abcde.mongodb.net/brecho_unesp?retryWrites=true&w=majority
   MONGO_DB_NAME=brecho_unesp
   ```
7. No terminal, execute o seed para criar os dados:
   ```bash
   python seed_mongo.py
   ```

---

#### Opção 2: Modo de Demonstração em Memória (Sem precisar configurar banco agora)
Se quiser apenas testar e validar todas as consultas, filtros e dashboard funcionando:
- Execute no seu terminal:
  ```bash
  python test_mongo_integration.py
  ```
            """
        )
        return

    st.markdown(
        f"**Onde o app está conectado**:\n\n"
        f"- Host: `{info['host']}`\n- Banco (Database): `{info['banco']}`\n"
        f"- Usuário: `{info['usuario']}`\n- Paradigma: `{info['esquema']}`"
    )
    if tabs.empty:
        st.warning(
            "Este banco MongoDB está **vazio**. Execute o script `seed_mongo.py` para popular o banco "
            "com as coleções e dados iniciais."
        )
        return

    st.write("Coleções que o app enxerga neste banco:")
    st.dataframe(tabs, hide_index=True, width="stretch")
    presentes = set(tabs["tabela"])
    faltam = [c for c in COLECOES_ESPERADAS if c not in presentes]
    if faltam:
        st.warning("Faltam coleções no banco: " + ", ".join(f"`{c}`" for c in faltam))
        st.info("Execute `python seed_mongo.py` para inicializar a estrutura completa.")
