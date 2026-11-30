"""Ciclo da transação: compra, pagamento, entrega, avaliação e suporte com MongoDB."""
from datetime import datetime
import pandas as pd

from ..db import get_db, traduzir_erros, proximo_id
from ..erros import ErroValidacao, NaoAutorizado


def _dados_transacao(db, id_t):
    t = db.transacoes.find_one({"id_transacao": int(id_t)})
    if not t:
        raise ErroValidacao("Transação não encontrada.")
    return {
        "comprador": str(t.get("comprador", {}).get("cpf", "")).strip(),
        "vendedor": str(t.get("vendedor", {}).get("cpf", "")).strip(),
        "id_anuncio": t.get("id_anuncio"),
        "status": t.get("status"),
        "doc": t
    }


def _exigir_comprador(db, id_t, cpf):
    dados = _dados_transacao(db, id_t)
    if dados["comprador"] != str(cpf).strip():
        raise NaoAutorizado("Apenas o comprador pode realizar esta operação.")
    return dados


def _exigir_vendedor(db, id_t, cpf):
    dados = _dados_transacao(db, id_t)
    if dados["vendedor"] != str(cpf).strip():
        raise NaoAutorizado("Apenas o vendedor pode realizar esta operação.")
    return dados


def criar_transacao(cpf_comprador, id_anuncio, metodo_pag, metodo_ent):
    """Reserva o anúncio e cria transação + pagamento + entrega de forma atômica."""
    with traduzir_erros():
        db = get_db()
        # Reserva atômica no anúncio
        anuncio = db.anuncios.find_one_and_update(
            {"id_anuncio": int(id_anuncio), "status": "Disponível"},
            {"$set": {"status": "Reservado"}},
            return_document=True
        )
        if not anuncio:
            return None  # alguém comprou antes

        vendedor_cpf = str(anuncio.get("vendedor", {}).get("cpf", "")).strip()
        vendedor_nome = anuncio.get("vendedor", {}).get("nome", "")
        if vendedor_cpf == str(cpf_comprador).strip():
            # Desfaz a reserva
            db.anuncios.update_one({"id_anuncio": int(id_anuncio)}, {"$set": {"status": "Disponível"}})
            raise NaoAutorizado("Você não pode comprar o seu próprio anúncio.")

        comprador = db.usuarios.find_one({"cpf": str(cpf_comprador).strip()})
        comprador_nome = comprador.get("nome", "") if comprador else ""

        id_t = proximo_id("id_transacao")
        valor = float(anuncio.get("preco", 0.0))

        nova_transacao = {
            "id_transacao": id_t,
            "id_anuncio": int(id_anuncio),
            "titulo_anuncio": anuncio.get("titulo"),
            "tipo_anuncio": anuncio.get("tipo"),
            "valor": valor,
            "status": "Pendente",
            "data_hora": datetime.utcnow(),
            "comprador": {
                "cpf": str(cpf_comprador).strip(),
                "nome": comprador_nome
            },
            "vendedor": {
                "cpf": vendedor_cpf,
                "nome": vendedor_nome
            },
            "pagamento": {
                "metodo": metodo_pag,
                "status": "Pendente",
                "valor": valor,
                "data_hora_pagamento": None
            },
            "entrega": {
                "metodo": metodo_ent,
                "status": "Pendente",
                "data_hora_envio": None,
                "data_recebimento": None
            },
            "avaliacao": None,
            "suportes": []
        }
        db.transacoes.insert_one(nova_transacao)
        return id_t


def _finalizar_se_completo(db, id_t):
    """Conclui a transação quando pagamento = Pago e entrega = Recebido."""
    t = db.transacoes.find_one({"id_transacao": int(id_t)})
    if not t:
        return
    pag_ok = t.get("pagamento", {}).get("status") == "Pago"
    ent_ok = t.get("entrega", {}).get("status") == "Recebido"
    if pag_ok and ent_ok:
        db.transacoes.update_one(
            {"id_transacao": int(id_t)},
            {"$set": {"status": "Concluída"}}
        )
        if t.get("tipo_anuncio") == "Venda":
            db.anuncios.update_one(
                {"id_anuncio": t.get("id_anuncio")},
                {"$set": {"status": "Vendido"}}
            )


def pagar(id_t, cpf):
    with traduzir_erros():
        db = get_db()
        _exigir_comprador(db, id_t, cpf)
        db.transacoes.update_one(
            {"id_transacao": int(id_t), "pagamento.status": "Pendente"},
            {"$set": {
                "pagamento.status": "Pago",
                "pagamento.data_hora_pagamento": datetime.utcnow()
            }}
        )
        _finalizar_se_completo(db, id_t)


def marcar_enviado(id_t, cpf):
    with traduzir_erros():
        db = get_db()
        _exigir_vendedor(db, id_t, cpf)
        db.transacoes.update_one(
            {"id_transacao": int(id_t), "entrega.status": "Pendente"},
            {"$set": {
                "entrega.status": "Enviado",
                "entrega.data_hora_envio": datetime.utcnow()
            }}
        )


def confirmar_recebimento(id_t, cpf):
    with traduzir_erros():
        db = get_db()
        _exigir_comprador(db, id_t, cpf)
        db.transacoes.update_one(
            {"id_transacao": int(id_t), "entrega.status": "Enviado"},
            {"$set": {
                "entrega.status": "Recebido",
                "entrega.data_recebimento": datetime.utcnow()
            }}
        )
        _finalizar_se_completo(db, id_t)


def avaliar_vendedor(id_t, cpf, nota):
    with traduzir_erros():
        db = get_db()
        dados = _exigir_comprador(db, id_t, cpf)
        if dados["status"] != "Concluída":
            raise ErroValidacao("Só é possível avaliar depois que a transação for concluída.")
        
        avaliacao = {
            "nota": float(nota),
            "cpf_avaliador": str(cpf).strip(),
            "data_hora": datetime.utcnow()
        }
        db.transacoes.update_one(
            {"id_transacao": int(id_t)},
            {"$set": {"avaliacao": avaliacao}}
        )


def abrir_chamado(id_t, cpf, descricao):
    with traduzir_erros():
        db = get_db()
        _exigir_comprador(db, id_t, cpf)
        chamado = {
            "id_suporte": proximo_id("id_suporte"),
            "cpf_cliente": str(cpf).strip(),
            "descricao": descricao.strip(),
            "status": "Aberto",
            "data_hora": datetime.utcnow()
        }
        db.transacoes.update_one(
            {"id_transacao": int(id_t)},
            {"$push": {"suportes": chamado}}
        )


def listar_transacoes(cpf, papel):
    """papel = 'comprador' ou 'vendedor'"""
    with traduzir_erros():
        db = get_db()
        campo_filtro = "comprador.cpf" if papel == "comprador" else "vendedor.cpf"
        docs = list(db.transacoes.find({campo_filtro: str(cpf).strip()}).sort("data_hora", -1))
        if not docs:
            return pd.DataFrame(columns=[
                "id_transacao", "data_hora", "valor", "status_transacao",
                "id_anuncio", "titulo", "tipo", "cpf_vendedor", "outra_parte",
                "pagamento", "metodo_pagamento", "entrega", "metodo_entrega"
            ])

        linhas = []
        for t in docs:
            comprador = t.get("comprador", {})
            vendedor = t.get("vendedor", {})
            outra_parte = vendedor.get("nome") if papel == "comprador" else comprador.get("nome")
            pag = t.get("pagamento") or {}
            ent = t.get("entrega") or {}
            linhas.append({
                "id_transacao": t.get("id_transacao"),
                "data_hora": t.get("data_hora"),
                "valor": float(t.get("valor", 0.0)),
                "status_transacao": t.get("status"),
                "id_anuncio": t.get("id_anuncio"),
                "titulo": t.get("titulo_anuncio"),
                "tipo": t.get("tipo_anuncio"),
                "cpf_vendedor": vendedor.get("cpf"),
                "outra_parte": outra_parte,
                "pagamento": pag.get("status"),
                "metodo_pagamento": pag.get("metodo"),
                "entrega": ent.get("status"),
                "metodo_entrega": ent.get("metodo")
            })
        return pd.DataFrame(linhas)


def contar_pendentes(cpf):
    with traduzir_erros():
        db = get_db()
        return db.transacoes.count_documents({
            "comprador.cpf": str(cpf).strip(),
            "status": "Pendente"
        })


def listar_chamados(cpf):
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$match": {"comprador.cpf": str(cpf).strip(), "suportes": {"$exists": True, "$ne": []}}},
            {"$unwind": "$suportes"},
            {"$match": {"suportes.cpf_cliente": str(cpf).strip()}},
            {"$project": {
                "id": "$suportes.id_suporte",
                "anuncio": "$titulo_anuncio",
                "descricao": "$suportes.descricao",
                "status": "$suportes.status",
                "data_hora": "$suportes.data_hora"
            }},
            {"$sort": {"data_hora": -1}}
        ]
        docs = list(db.transacoes.aggregate(pipeline))
        if not docs:
            return pd.DataFrame(columns=["id", "anuncio", "descricao", "status", "data_hora"])
        return pd.DataFrame(docs)[["id", "anuncio", "descricao", "status", "data_hora"]]
