"""Anúncios, categorias, tags e busca avançada com MongoDB."""
from datetime import datetime, timedelta
import pandas as pd

from . import armazenamento
from ..db import get_db, traduzir_erros, proximo_id
from ..erros import ErroValidacao, NaoAutorizado

ORDENS_BUSCA = {
    "Mais recentes": ("data_hora_publicacao", -1),
    "Menor preço": ("preco", 1),
    "Maior preço": ("preco", -1),
    "Melhor avaliados": ("nota_vendedor", -1),
    "Mais comentados": ("comentarios_qtd", -1),
}


def buscar_anuncios(apenas_disponiveis=True, id_anuncio=None):
    with traduzir_erros():
        db = get_db()
        filtro = {}
        if apenas_disponiveis:
            filtro["status"] = "Disponível"
        if id_anuncio is not None:
            filtro["id_anuncio"] = int(id_anuncio)

        cursor = db.anuncios.find(filtro).sort("data_hora_publicacao", -1)
        docs = list(cursor)
        if not docs:
            return pd.DataFrame()

        linhas = []
        for a in docs:
            item = a.get("item") or {}
            vendedor = a.get("vendedor") or {}
            emprestimo = a.get("emprestimo") or {}
            fotos = a.get("fotos") or []
            tags = item.get("tags") or []
            linhas.append({
                "id_anuncio": a.get("id_anuncio"),
                "titulo": a.get("titulo"),
                "descricao_anuncio": a.get("descricao"),
                "preco": float(a.get("preco", 0.0)),
                "tipo": a.get("tipo"),
                "status": a.get("status"),
                "data_hora_publicacao": a.get("data_hora_publicacao"),
                "cpf_vendedor": str(vendedor.get("cpf", "")).strip(),
                "vendedor": vendedor.get("nome"),
                "id_item": item.get("id_item", a.get("id_anuncio")),
                "item": item.get("nome"),
                "marca": item.get("marca"),
                "estado": item.get("estado"),
                "descricao_item": item.get("descricao"),
                "nome_categoria": item.get("categoria"),
                "prazo": emprestimo.get("prazo") if emprestimo else None,
                "foto": fotos[0] if fotos else None,
                "tags": ", ".join(tags) if tags else None
            })
        df = pd.DataFrame(linhas)
        for c in ["descricao_anuncio", "marca", "descricao_item", "foto", "tags"]:
            if c in df.columns:
                df[c] = df[c].astype(object).where(df[c].notna(), None)
        return df


def listar_fotos(id_anuncio):
    with traduzir_erros():
        db = get_db()
        a = db.anuncios.find_one({"id_anuncio": int(id_anuncio)}, {"fotos": 1})
        if not a or not a.get("fotos"):
            return pd.DataFrame(columns=["url_foto"])
        return pd.DataFrame([{"url_foto": url} for url in a["fotos"]])


def listar_do_vendedor(cpf):
    with traduzir_erros():
        db = get_db()
        docs = list(db.anuncios.find({"vendedor.cpf": str(cpf).strip()}).sort("data_hora_publicacao", -1))
        if not docs:
            return pd.DataFrame(columns=["id", "titulo", "tipo", "preco", "status", "item", "publicado_em", "bloqueado"])

        anuncios_com_transacao = set(db.transacoes.distinct("id_anuncio"))
        linhas = []
        for a in docs:
            item = a.get("item") or {}
            bloqueado = (a.get("status") != "Disponível") or (a.get("id_anuncio") in anuncios_com_transacao)
            linhas.append({
                "id": a.get("id_anuncio"),
                "titulo": a.get("titulo"),
                "tipo": a.get("tipo"),
                "preco": float(a.get("preco", 0.0)),
                "status": a.get("status"),
                "item": item.get("nome"),
                "publicado_em": a.get("data_hora_publicacao"),
                "bloqueado": bloqueado
            })
        return pd.DataFrame(linhas)


def listar_categorias():
    with traduzir_erros():
        db = get_db()
        cats = list(db.categorias.find({}, {"_id": 0, "nome_categoria": 1, "nome_categoria_pai": 1}).sort("nome_categoria", 1))
        return pd.DataFrame(cats) if cats else pd.DataFrame(columns=["nome_categoria", "nome_categoria_pai"])


def criar_categoria(nome, pai=None):
    with traduzir_erros():
        db = get_db()
        nome = nome.strip()
        pai = pai.strip() if pai else None
        
        # Calcular ancestrais para busca rápida hierárquica
        ancestrais = []
        if pai:
            cat_pai = db.categorias.find_one({"nome_categoria": pai})
            if cat_pai:
                ancestrais = cat_pai.get("ancestrais", []) + [pai]

        db.categorias.update_one(
            {"nome_categoria": nome},
            {"$set": {
                "nome_categoria": nome,
                "nome_categoria_pai": pai,
                "ancestrais": ancestrais
            }},
            upsert=True
        )


def listar_tags():
    with traduzir_erros():
        db = get_db()
        tags = db.anuncios.distinct("item.tags")
        if not tags:
            return pd.DataFrame(columns=["nome_tag"])
        tags_sorted = sorted([t for t in tags if t])
        return pd.DataFrame([{"nome_tag": t} for t in tags_sorted])


def preco_maximo():
    with traduzir_erros():
        db = get_db()
        doc = db.anuncios.find_one(sort=[("preco", -1)])
        if doc and "preco" in doc:
            return float(doc["preco"])
        return 0.0


def criar_anuncio(cpf, d):
    if not d["titulo"].strip() or not d["item"].strip():
        raise ErroValidacao("Título e nome do item são obrigatórios.")
    tags = sorted({t.strip().lower() for t in d["tags"] if t.strip()})
    urls = armazenamento.enviar_fotos(d["fotos"])

    with traduzir_erros():
        db = get_db()
        u = db.usuarios.find_one({"cpf": str(cpf).strip()})
        vendedor_nome = u.get("nome", "") if u else ""
        
        id_anuncio = proximo_id("id_anuncio")
        novo_doc = {
            "id_anuncio": id_anuncio,
            "titulo": d["titulo"].strip(),
            "descricao": d["descricao"].strip() if d["descricao"] else None,
            "preco": float(d["preco"]),
            "tipo": d["tipo"],
            "status": "Disponível",
            "data_hora_publicacao": datetime.utcnow(),
            "vendedor": {
                "cpf": str(cpf).strip(),
                "nome": vendedor_nome
            },
            "item": {
                "id_item": id_anuncio,
                "nome": d["item"].strip(),
                "marca": d["marca"].strip() if d["marca"] else None,
                "descricao": d["descricao_item"].strip() if d["descricao_item"] else None,
                "estado": d["estado"],
                "reestocavel": d["reestocavel"],
                "categoria": d["categoria"],
                "tags": tags
            },
            "emprestimo": {"prazo": d["prazo"]} if d["tipo"] == "Empréstimo" else None,
            "fotos": urls,
            "comentarios": []
        }
        db.anuncios.insert_one(novo_doc)
        return id_anuncio


def _anuncio_alteravel(db, cpf, id_anuncio):
    a = db.anuncios.find_one({"id_anuncio": int(id_anuncio)})
    if not a:
        raise ErroValidacao("Anúncio não encontrado.")
    if a.get("vendedor", {}).get("cpf") != str(cpf).strip():
        raise NaoAutorizado("Só quem publicou o anúncio pode alterá-lo.")
    tem_transacao = db.transacoes.find_one({"id_anuncio": int(id_anuncio)}) is not None
    if a.get("status") != "Disponível" or tem_transacao:
        raise ErroValidacao("Anúncios que já entraram em uma transação não podem ser alterados.")
    return a


def editar_anuncio(cpf, id_anuncio, d):
    if not d["titulo"].strip() or not d["item"].strip():
        raise ErroValidacao("Título e nome do item são obrigatórios.")
    tags = sorted({t.strip().lower() for t in d["tags"] if t.strip()})
    removidas = set(d["fotos_removidas"])

    with traduzir_erros():
        db = get_db()
        a = _anuncio_alteravel(db, cpf, id_anuncio)
        fotos_atuais = [f for f in a.get("fotos", []) if f not in removidas]
        if len(fotos_atuais) + len(d["fotos_novas"]) > armazenamento.MAX_FOTOS:
            raise ErroValidacao(f"Um anúncio pode ter no máximo {armazenamento.MAX_FOTOS} fotos.")

    urls = armazenamento.enviar_fotos(d["fotos_novas"])

    with traduzir_erros():
        db = get_db()
        novas_fotos = fotos_atuais + urls
        update_set = {
            "titulo": d["titulo"].strip(),
            "descricao": d["descricao"].strip() if d["descricao"] else None,
            "preco": float(d["preco"]),
            "item.nome": d["item"].strip(),
            "item.marca": d["marca"].strip() if d["marca"] else None,
            "item.descricao": d["descricao_item"].strip() if d["descricao_item"] else None,
            "item.estado": d["estado"],
            "item.categoria": d["categoria"],
            "item.tags": tags,
            "fotos": novas_fotos
        }
        if a.get("tipo") == "Empréstimo":
            update_set["emprestimo.prazo"] = d["prazo"]

        db.anuncios.update_one({"id_anuncio": int(id_anuncio)}, {"$set": update_set})

    armazenamento.remover_fotos(list(removidas))
    return list(removidas)


def apagar_anuncio(cpf, id_anuncio):
    with traduzir_erros():
        db = get_db()
        a = _anuncio_alteravel(db, cpf, id_anuncio)
        fotos = a.get("fotos", [])
        db.anuncios.delete_one({"id_anuncio": int(id_anuncio)})
        db.mensagens.delete_many({"id_anuncio": int(id_anuncio)})
    armazenamento.remover_fotos(fotos)


def _obter_categorias_descendentes(db, categoria):
    """Busca a categoria e todas as suas subcategorias na hierarquia MongoDB."""
    filhas = list(db.categorias.find({
        "$or": [
            {"nome_categoria": categoria},
            {"nome_categoria_pai": categoria},
            {"ancestrais": categoria}
        ]
    }))
    return [c["nome_categoria"] for c in filhas] if filhas else [categoria]


def busca_avancada(texto="", categoria="", tags=(), estados=(), tipo="Todos", nota_min=0.0,
                   faixa=(0.0, 0.0), dias=0, ordem="Mais recentes"):
    """Retorna (DataFrame, representação de query MongoDB MQL) dos anúncios disponíveis."""
    with traduzir_erros():
        db = get_db()
        
        # Pré-computar médias de avaliação dos vendedores
        pipeline_notas = [
            {"$match": {"avaliacao": {"$ne": None}}},
            {"$group": {
                "_id": "$vendedor.cpf",
                "nota_media": {"$avg": "$avaliacao.nota"},
                "avaliacoes": {"$sum": 1}
            }}
        ]
        notas_dict = {
            doc["_id"]: {"nota_media": doc["nota_media"], "avaliacoes": doc["avaliacoes"]}
            for doc in db.transacoes.aggregate(pipeline_notas)
        }

        filtro = {
            "status": "Disponível"
        }
        if faixa and len(faixa) == 2 and faixa[1] > 0:
            filtro["preco"] = {"$gte": float(faixa[0]), "$lte": float(faixa[1])}

        if categoria:
            subcats = _obter_categorias_descendentes(db, categoria)
            filtro["item.categoria"] = {"$in": subcats}

        if texto.strip():
            regex = {"$regex": texto.strip(), "$options": "i"}
            filtro["$or"] = [
                {"titulo": regex},
                {"item.nome": regex},
                {"item.marca": regex},
                {"item.tags": regex}
            ]

        if tags:
            filtro["item.tags"] = {"$all": list(tags)}

        if estados:
            filtro["item.estado"] = {"$in": list(estados)}

        if tipo != "Todos":
            filtro["tipo"] = tipo

        if dias > 0:
            data_limite = datetime.utcnow() - timedelta(days=int(dias))
            filtro["data_hora_publicacao"] = {"$gte": data_limite}

        docs = list(db.anuncios.find(filtro))
        linhas = []
        for a in docs:
            vendedor = a.get("vendedor") or {}
            v_cpf = vendedor.get("cpf", "")
            item = a.get("item") or {}
            fotos = a.get("fotos") or []
            comentarios = a.get("comentarios") or []
            emprestimo = a.get("emprestimo") or {}
            
            nota_info = notas_dict.get(v_cpf, {"nota_media": 0.0, "avaliacoes": 0})
            nota_v = nota_info["nota_media"]
            
            if nota_min > 0 and nota_v < nota_min:
                continue

            linhas.append({
                "id": a.get("id_anuncio"),
                "titulo": a.get("titulo"),
                "tipo": a.get("tipo"),
                "preco": float(a.get("preco", 0.0)),
                "item": item.get("nome"),
                "marca": item.get("marca"),
                "estado": item.get("estado"),
                "categoria": item.get("categoria"),
                "vendedor": vendedor.get("nome"),
                "prazo": emprestimo.get("prazo") if emprestimo else None,
                "foto": fotos[0] if fotos else None,
                "nota_vendedor": round(nota_v, 1) if nota_v else 0.0,
                "avaliacoes": nota_info["avaliacoes"],
                "comentarios": len(comentarios),
                "tags": ", ".join(item.get("tags", [])),
                "publicado_em": a.get("data_hora_publicacao")
            })

        df = pd.DataFrame(linhas)
        if not df.empty:
            campo, direcao = ORDENS_BUSCA.get(ordem, ("publicado_em", -1))
            asc = (direcao == 1)
            df = df.sort_values(by=campo if campo in df.columns else "publicado_em", ascending=asc)

        # Representação textual da query MQL para exibição na UI
        mql_str = f"db.anuncios.find({filtro}).sort({{{ORDENS_BUSCA.get(ordem, ('data_hora_publicacao', -1))[0]}: {ORDENS_BUSCA.get(ordem, ('data_hora_publicacao', -1))[1]}}})"
        return df, mql_str
