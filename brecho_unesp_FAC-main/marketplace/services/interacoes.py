"""Mensagens privadas e comentários públicos dos anúncios com MongoDB."""
from datetime import datetime
import pandas as pd

from ..db import get_db, traduzir_erros, proximo_id


def listar_mensagens(id_anuncio, meu_cpf, outro_cpf):
    with traduzir_erros():
        db = get_db()
        id_a = int(id_anuncio)
        meu = str(meu_cpf).strip()
        outro = str(outro_cpf).strip()
        
        filtro = {
            "id_anuncio": id_a,
            "$or": [
                {"cpf_remetente": meu, "cpf_destinatario": outro},
                {"cpf_remetente": outro, "cpf_destinatario": meu}
            ]
        }
        msgs = list(db.mensagens.find(filtro).sort("data_hora", 1))
        if not msgs:
            return pd.DataFrame(columns=["cpf_remetente", "texto", "data_hora", "nome"])
        
        # Obter nomes dos remetentes
        cpfs = list({m["cpf_remetente"] for m in msgs})
        usuarios_map = {u["cpf"]: u.get("nome", "") for u in db.usuarios.find({"cpf": {"$in": cpfs}})}
        
        dados = []
        for m in msgs:
            dados.append({
                "cpf_remetente": m["cpf_remetente"],
                "texto": m["texto"],
                "data_hora": m.get("data_hora"),
                "nome": usuarios_map.get(m["cpf_remetente"], m["cpf_remetente"])
            })
        return pd.DataFrame(dados)


def enviar_mensagem(cpf_remetente, cpf_destinatario, id_anuncio, texto):
    with traduzir_erros():
        db = get_db()
        db.mensagens.insert_one({
            "id_anuncio": int(id_anuncio),
            "cpf_remetente": str(cpf_remetente).strip(),
            "cpf_destinatario": str(cpf_destinatario).strip(),
            "texto": texto.strip(),
            "data_hora": datetime.utcnow()
        })


def listar_conversas(cpf):
    with traduzir_erros():
        db = get_db()
        meu_cpf = str(cpf).strip()
        
        filtro = {"$or": [{"cpf_remetente": meu_cpf}, {"cpf_destinatario": meu_cpf}]}
        mensagens = list(db.mensagens.find(filtro))
        if not mensagens:
            return pd.DataFrame(columns=["id_anuncio", "titulo", "outro_cpf", "outro_nome"])
        
        # Identificar pares (id_anuncio, outro_cpf)
        conversas_set = set()
        for m in mensagens:
            outro = m["cpf_destinatario"] if m["cpf_remetente"] == meu_cpf else m["cpf_remetente"]
            conversas_set.add((m["id_anuncio"], outro))
        
        # Carregar anúncios e usuários
        anuncios_ids = list({c[0] for c in conversas_set})
        outros_cpfs = list({c[1] for c in conversas_set})
        
        anuncios_map = {a["id_anuncio"]: a.get("titulo", "") for a in db.anuncios.find({"id_anuncio": {"$in": anuncios_ids}})}
        usuarios_map = {u["cpf"]: u.get("nome", "") for u in db.usuarios.find({"cpf": {"$in": outros_cpfs}})}
        
        linhas = []
        for id_a, outro in conversas_set:
            linhas.append({
                "id_anuncio": id_a,
                "titulo": anuncios_map.get(id_a, f"Anúncio #{id_a}"),
                "outro_cpf": outro,
                "outro_nome": usuarios_map.get(outro, outro)
            })
        return pd.DataFrame(linhas)


def listar_comentarios(id_anuncio):
    with traduzir_erros():
        db = get_db()
        anuncio = db.anuncios.find_one({"id_anuncio": int(id_anuncio)}, {"comentarios": 1})
        if not anuncio or "comentarios" not in anuncio or not anuncio["comentarios"]:
            return pd.DataFrame(columns=["texto", "data_hora", "nome"])
        
        comentarios = list(anuncio["comentarios"])
        # ordenar decrescente pela data_hora
        comentarios.sort(key=lambda c: c.get("data_hora") or datetime.min, reverse=True)
        return pd.DataFrame(comentarios)[["texto", "data_hora", "nome"]]


def publicar_comentario(cpf, id_anuncio, texto):
    with traduzir_erros():
        db = get_db()
        u = db.usuarios.find_one({"cpf": str(cpf).strip()})
        nome = u.get("nome", "") if u else ""
        
        novo_comentario = {
            "id_comentario": proximo_id("id_comentario"),
            "cpf_comentador": str(cpf).strip(),
            "nome": nome,
            "texto": texto.strip(),
            "data_hora": datetime.utcnow()
        }
        
        db.anuncios.update_one(
            {"id_anuncio": int(id_anuncio)},
            {"$push": {"comentarios": novo_comentario}}
        )
