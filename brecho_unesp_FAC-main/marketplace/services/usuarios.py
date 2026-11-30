"""Usuários: login, cadastro, perfil e cartões com MongoDB."""
import pandas as pd
from datetime import datetime

from ..db import get_db, traduzir_erros
from ..erros import ErroValidacao


def buscar_por_email(email):
    with traduzir_erros():
        db = get_db()
        u = db.usuarios.find_one({"email": email.strip()})
        if not u:
            return None
        u["cpf"] = str(u["cpf"]).strip()
        u.pop("_id", None)
        return u


def cadastrar(cpf, nome, email, data_nascimento):
    if not (str(cpf).isdigit() and len(str(cpf)) == 11):
        raise ErroValidacao("CPF deve ter 11 dígitos.")
    if not nome.strip() or not email.strip():
        raise ErroValidacao("Preencha nome e e-mail.")
    with traduzir_erros():
        db = get_db()
        if db.usuarios.find_one({"$or": [{"cpf": cpf.strip()}, {"email": email.strip()}]}):
            raise ErroValidacao("Usuário já cadastrado com este CPF ou e-mail.")
        
        # Converte data_nascimento se for date/string
        data_nasc_dt = data_nascimento
        if hasattr(data_nascimento, "isoformat"):
            data_nasc_dt = data_nascimento.isoformat()

        db.usuarios.insert_one({
            "cpf": cpf.strip(),
            "nome": nome.strip(),
            "email": email.strip(),
            "data_nascimento": str(data_nasc_dt),
            "foto": None,
            "bio": None,
            "cartoes": [],
            "criado_em": datetime.utcnow()
        })


def obter_perfil(cpf):
    with traduzir_erros():
        db = get_db()
        atual = db.usuarios.find_one({"cpf": cpf.strip()})
        if not atual:
            raise ErroValidacao("Usuário não encontrado.")
        atual.pop("_id", None)
        resultado = {}
        for k, v in atual.items():
            if isinstance(v, (list, dict)):
                resultado[k] = v
            elif pd.isna(v):
                resultado[k] = None
            else:
                resultado[k] = v
        return resultado


def nota_media(cpf):
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$match": {"vendedor.cpf": cpf.strip(), "avaliacao": {"$ne": None}}},
            {"$group": {
                "_id": "$vendedor.cpf",
                "media": {"$avg": "$avaliacao.nota"},
                "qtd": {"$sum": 1}
            }}
        ]
        res = list(db.transacoes.aggregate(pipeline))
        if res:
            return pd.Series({"media": float(res[0]["media"]), "qtd": int(res[0]["qtd"])})
        return pd.Series({"media": None, "qtd": 0})


def atualizar_perfil(cpf, nome, foto, bio):
    with traduzir_erros():
        db = get_db()
        db.usuarios.update_one(
            {"cpf": cpf.strip()},
            {"$set": {
                "nome": nome.strip(),
                "foto": foto.strip() if foto else None,
                "bio": bio.strip() if bio else None
            }}
        )


def listar_cartoes(cpf):
    """Cartões do usuário, só com os 4 últimos dígitos visíveis."""
    with traduzir_erros():
        db = get_db()
        u = db.usuarios.find_one({"cpf": cpf.strip()}, {"cartoes": 1})
        if not u or "cartoes" not in u or not u["cartoes"]:
            return pd.DataFrame(columns=["numero", "metodo"])
        
        cartoes = []
        for c in u["cartoes"]:
            num = str(c.get("numero", ""))
            cartoes.append({
                "numero": "•••• " + num[-4:] if len(num) >= 4 else num,
                "metodo": c.get("metodo", "")
            })
        return pd.DataFrame(cartoes)


def adicionar_cartao(cpf, numero, metodo):
    with traduzir_erros():
        db = get_db()
        db.usuarios.update_one(
            {"cpf": cpf.strip()},
            {"$push": {
                "cartoes": {
                    "numero": numero.strip(),
                    "metodo": metodo
                }
            }}
        )
