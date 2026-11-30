"""Consultas analíticas usadas pelo Dashboard com MongoDB Aggregation Pipelines."""
from datetime import datetime, timedelta
import pandas as pd

from ..db import get_db, traduzir_erros


def indicadores_gerais():
    with traduzir_erros():
        db = get_db()
        usuarios = db.usuarios.count_documents({})
        disponiveis = db.anuncios.count_documents({"status": "Disponível"})
        concluidas = db.transacoes.count_documents({"status": "Concluída"})
        
        pipeline_vol = [
            {"$match": {"status": "Concluída"}},
            {"$group": {"_id": None, "volume": {"$sum": "$valor"}}}
        ]
        res_vol = list(db.transacoes.aggregate(pipeline_vol))
        volume = float(res_vol[0]["volume"]) if res_vol else 0.0

        return pd.Series({
            "usuarios": usuarios,
            "disponiveis": disponiveis,
            "concluidas": concluidas,
            "volume": volume
        })


def anuncios_por_categoria():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$group": {"_id": "$item.categoria", "anuncios": {"$sum": 1}}},
            {"$project": {"categoria": "$_id", "anuncios": 1, "_id": 0}},
            {"$sort": {"anuncios": -1}}
        ]
        res = list(db.anuncios.aggregate(pipeline))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["categoria", "anuncios"])


def anuncios_por_status():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$group": {"_id": "$status", "qtd": {"$sum": 1}}},
            {"$project": {"status": "$_id", "qtd": 1, "_id": 0}}
        ]
        res = list(db.anuncios.aggregate(pipeline))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["status", "qtd"])


def publicacoes_por_semana():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$group": {
                "_id": {
                    "$dateToString": {
                        "format": "%Y-%U",
                        "date": "$data_hora_publicacao"
                    }
                },
                "primeiro_dia": {"$min": "$data_hora_publicacao"},
                "anuncios": {"$sum": 1}
            }},
            {"$sort": {"primeiro_dia": 1}}
        ]
        res = list(db.anuncios.aggregate(pipeline))
        if not res:
            return pd.DataFrame(columns=["semana", "anuncios", "media_movel_3_semanas"])
        
        df = pd.DataFrame([{
            "semana": r["primeiro_dia"].strftime("%Y-%m-%d") if isinstance(r["primeiro_dia"], datetime) else str(r["primeiro_dia"]),
            "anuncios": r["anuncios"]
        } for r in res])
        
        # Média móvel com janela de 3 períodos
        df["media_movel_3_semanas"] = df["anuncios"].rolling(window=3, min_periods=1).mean()
        return df


def preco_por_categoria_raiz():
    with traduzir_erros():
        db = get_db()
        # Mapeia cada categoria para sua categoria raiz
        cats = list(db.categorias.find({}, {"nome_categoria": 1, "nome_categoria_pai": 1, "ancestrais": 1}))
        raiz_map = {}
        for c in cats:
            anc = c.get("ancestrais") or []
            if anc:
                raiz_map[c["nome_categoria"]] = anc[0]
            else:
                raiz_map[c["nome_categoria"]] = c["nome_categoria"]

        pipeline = [
            {"$match": {"tipo": "Venda"}},
            {"$project": {"categoria": "$item.categoria", "preco": "$preco"}}
        ]
        docs = list(db.anuncios.aggregate(pipeline))
        if not docs:
            return pd.DataFrame(columns=["categoria_raiz", "anuncios", "preco_medio"])

        grupos = {}
        for d in docs:
            cat = d.get("categoria")
            raiz = raiz_map.get(cat, cat or "Outros")
            if raiz not in grupos:
                grupos[raiz] = []
            grupos[raiz].append(float(d.get("preco", 0.0)))

        linhas = []
        for raiz, precos in grupos.items():
            linhas.append({
                "categoria_raiz": raiz,
                "anuncios": len(precos),
                "preco_medio": float(sum(precos) / len(precos)) if precos else 0.0
            })
        df = pd.DataFrame(linhas)
        return df.sort_values(by="preco_medio", ascending=False) if not df.empty else df


def precos_por_estado():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$match": {"tipo": "Venda"}},
            {"$project": {"estado": "$item.estado", "preco": "$preco", "_id": 0}}
        ]
        res = list(db.anuncios.aggregate(pipeline))
        for r in res:
            r["preco"] = float(r.get("preco", 0.0))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["estado", "preco"])


def categoria_por_estado():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$group": {
                "_id": {"categoria": "$item.categoria", "estado": "$item.estado"},
                "qtd": {"$sum": 1}
            }},
            {"$project": {
                "categoria": "$_id.categoria",
                "estado": "$_id.estado",
                "qtd": 1,
                "_id": 0
            }}
        ]
        res = list(db.anuncios.aggregate(pipeline))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["categoria", "estado", "qtd"])


def tags_mais_usadas():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$unwind": "$item.tags"},
            {"$group": {"_id": "$item.tags", "anuncios": {"$sum": 1}}},
            {"$project": {"tag": "$_id", "anuncios": 1, "_id": 0}},
            {"$sort": {"anuncios": -1}},
            {"$limit": 10}
        ]
        res = list(db.anuncios.aggregate(pipeline))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["tag", "anuncios"])


def conversao_por_categoria():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$group": {
                "_id": "$item.categoria",
                "total": {"$sum": 1},
                "vendidos": {
                    "$sum": {"$cond": [{"$eq": ["$status", "Vendido"]}, 1, 0]}
                }
            }},
            {"$project": {
                "categoria": "$_id",
                "total": 1,
                "vendidos": 1,
                "taxa_conversao": {
                    "$round": [{"$multiply": [{"$divide": ["$vendidos", "$total"]}, 100]}, 1]
                },
                "_id": 0
            }},
            {"$sort": {"taxa_conversao": -1}}
        ]
        res = list(db.anuncios.aggregate(pipeline))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["categoria", "total", "vendidos", "taxa_conversao"])


def usuarios_por_faixa_etaria():
    with traduzir_erros():
        db = get_db()
        usuarios = list(db.usuarios.find({}, {"data_nascimento": 1}))
        if not usuarios:
            return pd.DataFrame(columns=["faixa", "usuarios"])
        
        hoje = datetime.utcnow().date()
        faixas = {"16-19": 0, "20-29": 0, "30-39": 0, "40-49": 0, "50+": 0}
        
        for u in usuarios:
            dn = u.get("data_nascimento")
            if not dn:
                continue
            if isinstance(dn, str):
                try:
                    dn = datetime.strptime(dn[:10], "%Y-%m-%d").date()
                except Exception:
                    continue
            elif isinstance(dn, datetime):
                dn = dn.date()

            idade = hoje.year - dn.year - ((hoje.month, hoje.day) < (dn.month, dn.day))
            if idade < 20:
                faixas["16-19"] += 1
            elif idade < 30:
                faixas["20-29"] += 1
            elif idade < 40:
                faixas["30-39"] += 1
            elif idade < 50:
                faixas["40-49"] += 1
            else:
                faixas["50+"] += 1

        linhas = [{"faixa": k, "usuarios": v} for k, v in faixas.items()]
        return pd.DataFrame(linhas)


def melhores_vendedores():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$match": {"status": "Concluída"}},
            {"$group": {
                "_id": "$vendedor.cpf",
                "nome": {"$first": "$vendedor.nome"},
                "vendas": {"$sum": 1},
                "faturamento": {"$sum": "$valor"},
                "avaliacoes": {
                    "$push": {
                        "$cond": [{"$ne": ["$avaliacao", None]}, "$avaliacao.nota", None]
                    }
                }
            }},
            {"$match": {"vendas": {"$gte": 1}}},
            {"$sort": {"faturamento": -1}},
            {"$limit": 10}
        ]
        res = list(db.transacoes.aggregate(pipeline))
        if not res:
            return pd.DataFrame(columns=["nome", "vendas", "faturamento", "nota_media"])

        linhas = []
        for r in res:
            notas = [n for n in r.get("avaliacoes", []) if n is not None]
            media = round(float(sum(notas) / len(notas)), 1) if notas else None
            linhas.append({
                "nome": r["nome"],
                "vendas": r["vendas"],
                "faturamento": float(r["faturamento"]),
                "nota_media": media
            })
        return pd.DataFrame(linhas)


def atividade_usuarios():
    with traduzir_erros():
        db = get_db()
        atividades = []

        # Anúncios
        for a in db.anuncios.aggregate([{"$group": {"_id": "$vendedor.nome", "qtd": {"$sum": 1}}}]):
            if a["_id"]:
                atividades.append({"nome": a["_id"], "acao": "Anúncios", "qtd": a["qtd"]})

        # Comentários
        for a in db.anuncios.aggregate([
            {"$unwind": "$comentarios"},
            {"$group": {"_id": "$comentarios.nome", "qtd": {"$sum": 1}}}
        ]):
            if a["_id"]:
                atividades.append({"nome": a["_id"], "acao": "Comentários", "qtd": a["qtd"]})

        # Mensagens
        cpfs_rem = db.mensagens.distinct("cpf_remetente")
        nomes_map = {u["cpf"]: u.get("nome", "") for u in db.usuarios.find({"cpf": {"$in": cpfs_rem}})}
        for m in db.mensagens.aggregate([{"$group": {"_id": "$cpf_remetente", "qtd": {"$sum": 1}}}]):
            nome = nomes_map.get(m["_id"], m["_id"])
            if nome:
                atividades.append({"nome": nome, "acao": "Mensagens", "qtd": m["qtd"]})

        # Compras
        for t in db.transacoes.aggregate([{"$group": {"_id": "$comprador.nome", "qtd": {"$sum": 1}}}]):
            if t["_id"]:
                atividades.append({"nome": t["_id"], "acao": "Compras", "qtd": t["qtd"]})

        if not atividades:
            return pd.DataFrame(columns=["nome", "acao", "qtd"])
        return pd.DataFrame(atividades)


def funil_transacoes():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$group": {
                "_id": None,
                "criadas": {"$sum": 1},
                "pagas": {"$sum": {"$cond": [{"$eq": ["$pagamento.status", "Pago"]}, 1, 0]}},
                "enviadas": {"$sum": {"$cond": [{"$in": ["$entrega.status", ["Enviado", "Recebido"]]}, 1, 0]}},
                "recebidas": {"$sum": {"$cond": [{"$eq": ["$entrega.status", "Recebido"]}, 1, 0]}},
                "concluidas": {"$sum": {"$cond": [{"$eq": ["$status", "Concluída"]}, 1, 0]}}
            }}
        ]
        res = list(db.transacoes.aggregate(pipeline))
        if res:
            r = res[0]
            r.pop("_id", None)
            return pd.Series(r)
        return pd.Series({"criadas": 0, "pagas": 0, "enviadas": 0, "recebidas": 0, "concluidas": 0})


def metodos_pagamento():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$group": {
                "_id": "$pagamento.metodo",
                "qtd": {"$sum": 1},
                "valor": {"$sum": "$pagamento.valor"}
            }},
            {"$project": {
                "metodo": "$_id",
                "qtd": 1,
                "valor": "$valor",
                "_id": 0
            }}
        ]
        res = list(db.transacoes.aggregate(pipeline))
        for r in res:
            r["valor"] = float(r.get("valor", 0.0))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["metodo", "qtd", "valor"])


def tempos_transacao():
    with traduzir_erros():
        db = get_db()
        docs = list(db.transacoes.find({
            "status": "Concluída",
            "pagamento.data_hora_pagamento": {"$ne": None},
            "entrega.data_hora_envio": {"$ne": None},
            "entrega.data_recebimento": {"$ne": None}
        }))
        if not docs:
            return pd.Series({"pag": 0.0, "env": 0.0, "rec": 0.0})

        diff_pag, diff_env, diff_rec = [], [], []
        for d in docs:
            t0 = d.get("data_hora")
            t_pag = d.get("pagamento", {}).get("data_hora_pagamento")
            t_env = d.get("entrega", {}).get("data_hora_envio")
            t_rec = d.get("entrega", {}).get("data_recebimento")

            if t0 and t_pag:
                diff_pag.append((t_pag - t0).total_seconds() / 3600.0)
            if t_pag and t_env:
                diff_env.append((t_env - t_pag).total_seconds() / 3600.0)
            if t_env and t_rec:
                diff_rec.append((t_rec - t_env).total_seconds() / 3600.0)

        return pd.Series({
            "pag": float(sum(diff_pag) / len(diff_pag)) if diff_pag else 0.0,
            "env": float(sum(diff_env) / len(diff_env)) if diff_env else 0.0,
            "rec": float(sum(diff_rec) / len(diff_rec)) if diff_rec else 0.0
        })


def chamados_por_categoria():
    with traduzir_erros():
        db = get_db()
        pipeline = [
            {"$match": {"suportes": {"$exists": True, "$ne": []}}},
            {"$unwind": "$suportes"},
            {"$lookup": {
                "from": "anuncios",
                "localField": "id_anuncio",
                "foreignField": "id_anuncio",
                "as": "detalhes_anuncio"
            }},
            {"$unwind": "$detalhes_anuncio"},
            {"$group": {
                "_id": {
                    "categoria": "$detalhes_anuncio.item.categoria",
                    "status": "$suportes.status"
                },
                "chamados": {"$sum": 1}
            }},
            {"$project": {
                "categoria": "$_id.categoria",
                "status": "$_id.status",
                "chamados": 1,
                "_id": 0
            }}
        ]
        res = list(db.transacoes.aggregate(pipeline))
        return pd.DataFrame(res) if res else pd.DataFrame(columns=["categoria", "status", "chamados"])
