"""
Script opcional de migração direta: PostgreSQL -> MongoDB.
Conecta a uma instância PostgreSQL existente (ex: Neon ou Supabase) e transforma
as tabelas relacionais em documentos desnormalizados no MongoDB.
"""
import os
import sys
from pymongo import MongoClient
import psycopg2
import psycopg2.extras

def migrar(pg_url, mongo_uri, mongo_db_name="brecho_unesp"):
    print(f"Conectando ao PostgreSQL...")
    pg_conn = psycopg2.connect(pg_url)
    pg_cur = pg_conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    print(f"Conectando ao MongoDB...")
    mongo_client = MongoClient(mongo_uri)
    db = mongo_client[mongo_db_name]

    print("Migrando Categorias...")
    pg_cur.execute("SELECT * FROM categoria")
    cats = pg_cur.fetchall()
    db.categorias.drop()
    cat_docs = []
    cat_map = {c["nome_categoria"]: c["nome_categoria_pai"] for c in cats}
    for c in cats:
        ancestrais = []
        pai = c["nome_categoria_pai"]
        while pai:
            ancestrais.insert(0, pai)
            pai = cat_map.get(pai)
        cat_docs.append({
            "nome_categoria": c["nome_categoria"],
            "nome_categoria_pai": c["nome_categoria_pai"],
            "ancestrais": ancestrais
        })
    if cat_docs:
        db.categorias.insert_many(cat_docs)

    print("Migrando Usuários e Cartões...")
    pg_cur.execute("SELECT * FROM usuario")
    usuarios = pg_cur.fetchall()
    pg_cur.execute("SELECT * FROM cartao")
    cartoes = pg_cur.fetchall()
    cartoes_por_cpf = {}
    for c in cartoes:
        cpf = c["cpf"].strip()
        cartoes_por_cpf.setdefault(cpf, []).append({"numero": c["numero"], "metodo": c["metodo"]})

    db.usuarios.drop()
    user_docs = []
    for u in usuarios:
        cpf = u["cpf"].strip()
        user_docs.append({
            "cpf": cpf,
            "nome": u["nome"],
            "email": u["email"],
            "data_nascimento": str(u["data_nascimento"]) if u.get("data_nascimento") else None,
            "foto": u.get("foto"),
            "bio": u.get("bio"),
            "cartoes": cartoes_por_cpf.get(cpf, [])
        })
    if user_docs:
        db.usuarios.insert_many(user_docs)

    print("Migrando Anúncios, Itens, Tags, Fotos e Empréstimos...")
    pg_cur.execute("SELECT * FROM anuncio")
    anuncios = pg_cur.fetchall()
    pg_cur.execute("SELECT * FROM item")
    itens = {i["id_item"]: i for i in pg_cur.fetchall()}
    pg_cur.execute("SELECT * FROM item_tag")
    tags_por_item = {}
    for t in pg_cur.fetchall():
        tags_por_item.setdefault(t["id_item"], []).append(t["nome_tag"])
    pg_cur.execute("SELECT * FROM foto_anuncio ORDER BY id_foto")
    fotos_por_anuncio = {}
    for f in pg_cur.fetchall():
        fotos_por_anuncio.setdefault(f["id_anuncio"], []).append(f["url_foto"])
    pg_cur.execute("SELECT * FROM emprestimo")
    emp_por_anuncio = {e["id_anuncio"]: e for e in pg_cur.fetchall()}
    pg_cur.execute("SELECT * FROM comentario ORDER BY data_hora")
    comentarios_por_anuncio = {}
    usuarios_map = {u["cpf"]: u["nome"] for u in usuarios}
    for com in pg_cur.fetchall():
        cpf_com = com["cpf_comentador"].strip()
        comentarios_por_anuncio.setdefault(com["id_anuncio"], []).append({
            "id_comentario": com.get("id_comentario"),
            "cpf_comentador": cpf_com,
            "nome": usuarios_map.get(cpf_com, ""),
            "texto": com["texto"],
            "data_hora": com["data_hora"]
        })

    db.anuncios.drop()
    anuncio_docs = []
    max_id_anuncio = 0
    for a in anuncios:
        id_a = a["id_anuncio"]
        max_id_anuncio = max(max_id_anuncio, id_a)
        it = itens.get(a["id_item"], {})
        v_cpf = a["cpf_vendedor"].strip()
        anuncio_docs.append({
            "id_anuncio": id_a,
            "titulo": a["titulo"],
            "descricao": a.get("descricao"),
            "preco": float(a["preco"]),
            "tipo": a["tipo"],
            "status": a["status"],
            "data_hora_publicacao": a["data_hora_publicacao"],
            "vendedor": {"cpf": v_cpf, "nome": usuarios_map.get(v_cpf, "")},
            "item": {
                "id_item": it.get("id_item", id_a),
                "nome": it.get("nome", ""),
                "marca": it.get("marca"),
                "descricao": it.get("descricao"),
                "estado": it.get("estado"),
                "reestocavel": it.get("reestocavel", False),
                "categoria": it.get("nome_categoria"),
                "tags": tags_por_item.get(it.get("id_item"), [])
            },
            "emprestimo": {"prazo": emp_por_anuncio[id_a]["prazo"]} if id_a in emp_por_anuncio else None,
            "fotos": fotos_por_anuncio.get(id_a, []),
            "comentarios": comentarios_por_anuncio.get(id_a, [])
        })
    if anuncio_docs:
        db.anuncios.insert_many(anuncio_docs)

    print("Migrando Transações, Pagamentos, Entregas, Avaliações e Suportes...")
    pg_cur.execute("SELECT * FROM transacao")
    transacoes = pg_cur.fetchall()
    pg_cur.execute("SELECT * FROM pagamento")
    pag_por_t = {p["id_transacao"]: p for p in pg_cur.fetchall()}
    pg_cur.execute("SELECT * FROM entrega")
    ent_por_t = {e["id_transacao"]: e for e in pg_cur.fetchall()}
    pg_cur.execute("SELECT * FROM avaliacao")
    avaliacoes = pg_cur.fetchall()
    # Mapear avaliacao para vendedor
    pg_cur.execute("SELECT * FROM suporte")
    suportes_por_anuncio = {}
    for s in pg_cur.fetchall():
        suportes_por_anuncio.setdefault(s["id_anuncio"], []).append({
            "id_suporte": s.get("id_suporte"),
            "cpf_cliente": s["cpf_cliente"].strip(),
            "descricao": s["descricao"],
            "status": s.get("status", "Aberto"),
            "data_hora": s.get("data_hora")
        })

    anuncios_dict = {a["id_anuncio"]: a for a in anuncios}
    db.transacoes.drop()
    t_docs = []
    max_id_t = 0
    for t in transacoes:
        id_t = t["id_transacao"]
        max_id_t = max(max_id_t, id_t)
        an = anuncios_dict.get(t["id_anuncio"], {})
        c_cpf = t["cpf_comprador"].strip()
        v_cpf = an.get("cpf_vendedor", "").strip()
        pag = pag_por_t.get(id_t, {})
        ent = ent_por_t.get(id_t, {})

        # Procurar avaliacao correspondente
        av_doc = None
        for av in avaliacoes:
            if av["cpf_avaliador"].strip() == c_cpf and av["cpf_avaliado"].strip() == v_cpf:
                av_doc = {"nota": float(av["nota"]), "cpf_avaliador": c_cpf, "data_hora": av.get("data_hora")}
                break

        t_docs.append({
            "id_transacao": id_t,
            "id_anuncio": t["id_anuncio"],
            "titulo_anuncio": an.get("titulo", ""),
            "tipo_anuncio": an.get("tipo", "Venda"),
            "valor": float(t["valor"]),
            "status": t["status"],
            "data_hora": t["data_hora"],
            "comprador": {"cpf": c_cpf, "nome": usuarios_map.get(c_cpf, "")},
            "vendedor": {"cpf": v_cpf, "nome": usuarios_map.get(v_cpf, "")},
            "pagamento": {
                "metodo": pag.get("metodo"),
                "status": pag.get("status"),
                "valor": float(pag.get("valor", t["valor"])),
                "data_hora_pagamento": pag.get("data_hora_pagamento")
            },
            "entrega": {
                "metodo": ent.get("metodo"),
                "status": ent.get("status"),
                "data_hora_envio": ent.get("data_hora_envio"),
                "data_recebimento": ent.get("data_recebimento")
            },
            "avaliacao": av_doc,
            "suportes": suportes_por_anuncio.get(t["id_anuncio"], [])
        })
    if t_docs:
        db.transacoes.insert_many(t_docs)

    print("Migrando Mensagens...")
    pg_cur.execute("SELECT * FROM mensagem ORDER BY data_hora")
    mensagens = pg_cur.fetchall()
    db.mensagens.drop()
    msg_docs = []
    for m in mensagens:
        msg_docs.append({
            "id_anuncio": m["id_anuncio"],
            "cpf_remetente": m["cpf_remetente"].strip(),
            "cpf_destinatario": m["cpf_destinatario"].strip(),
            "texto": m["texto"],
            "data_hora": m["data_hora"]
        })
    if msg_docs:
        db.mensagens.insert_many(msg_docs)

    db.counters.drop()
    db.counters.insert_many([
        {"_id": "id_anuncio", "seq": max_id_anuncio},
        {"_id": "id_transacao", "seq": max_id_t},
        {"_id": "id_comentario", "seq": 100},
        {"_id": "id_suporte", "seq": 100}
    ])

    print("Migração PostgreSQL -> MongoDB concluída com êxito!")
    pg_conn.close()
    mongo_client.close()

if __name__ == "__main__":
    pg = os.getenv("DATABASE_URL")
    mongo = os.getenv("MONGO_URI", "mongodb://localhost:27017/brecho_unesp")
    if not pg:
        print("DATABASE_URL não configurada no ambiente. Para popular banco direto, execute 'python seed_mongo.py'.")
    else:
        migrar(pg, mongo)
