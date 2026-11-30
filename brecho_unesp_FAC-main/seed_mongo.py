"""
Script de Seed e Inicialização do Banco NoSQL MongoDB - Brechó da Unesp.
Popula as coleções:
  - usuarios (com subdocumentos de cartões)
  - categorias (com caminhos hierárquicos e ancestrais)
  - anuncios (com itens embutidos, tags, fotos, empréstimos e comentários)
  - transacoes (com pagamento, entrega, avaliação e chamados de suporte embutidos)
  - mensagens (chat privado por anúncio)
  - counters (sequenciais automáticos para IDs legíveis)
"""
import os
import sys
from datetime import datetime, timedelta
from pymongo import MongoClient

# Carregar variáveis de ambiente
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from marketplace.config import MONGO_URI, MONGO_DB_NAME

def get_connection():
    print(f"Conectando ao MongoDB em: {MONGO_URI} (Database: {MONGO_DB_NAME})")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client[MONGO_DB_NAME]
    return client, db

def popular_banco(db):
    print("Limpando coleções existentes para carga inicial...")
    db.usuarios.drop()
    db.categorias.drop()
    db.anuncios.drop()
    db.transacoes.drop()
    db.mensagens.drop()
    db.counters.drop()

    print("Inserindo categorias hierárquicas...")
    categorias_dados = [
        {"nome_categoria": "Livros e Apostilas", "nome_categoria_pai": None, "ancestrais": []},
        {"nome_categoria": "Livros Didáticos", "nome_categoria_pai": "Livros e Apostilas", "ancestrais": ["Livros e Apostilas"]},
        {"nome_categoria": "Literatura e Ficção", "nome_categoria_pai": "Livros e Apostilas", "ancestrais": ["Livros e Apostilas"]},
        {"nome_categoria": "Eletrônicos e Informática", "nome_categoria_pai": None, "ancestrais": []},
        {"nome_categoria": "Calculadoras e Acessórios", "nome_categoria_pai": "Eletrônicos e Informática", "ancestrais": ["Eletrônicos e Informática"]},
        {"nome_categoria": "Informática e Peças", "nome_categoria_pai": "Eletrônicos e Informática", "ancestrais": ["Eletrônicos e Informática"]},
        {"nome_categoria": "Vestuário e Calçados", "nome_categoria_pai": None, "ancestrais": []},
        {"nome_categoria": "Roupas Acadêmicas / Jalecos", "nome_categoria_pai": "Vestuário e Calçados", "ancestrais": ["Vestuário e Calçados"]},
        {"nome_categoria": "Camisetas e Agasalhos", "nome_categoria_pai": "Vestuário e Calçados", "ancestrais": ["Vestuário e Calçados"]},
        {"nome_categoria": "Instrumentos e Materiais de Desenho", "nome_categoria_pai": None, "ancestrais": []},
    ]
    db.categorias.insert_many(categorias_dados)

    print("Inserindo usuários com subdocumentos de cartões...")
    agora = datetime.utcnow()
    usuarios_dados = [
        {
            "cpf": "11122233344",
            "nome": "Ana Clara Silva",
            "email": "ana.silva@unesp.br",
            "data_nascimento": "2002-05-14",
            "foto": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=150",
            "bio": "Estudante de Engenharia Ambiental. Desapegando de livros e materiais.",
            "cartoes": [
                {"numero": "4111111111111234", "metodo": "Crédito"}
            ],
            "criado_em": agora - timedelta(days=60)
        },
        {
            "cpf": "22233344455",
            "nome": "Bruno Henrique Santos",
            "email": "bruno.santos@unesp.br",
            "data_nascimento": "2000-11-20",
            "foto": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150",
            "bio": "Ciência da Computação. Colecionador de tecnologia e periféricos.",
            "cartoes": [
                {"numero": "5500000000005678", "metodo": "Débito"}
            ],
            "criado_em": agora - timedelta(days=90)
        },
        {
            "cpf": "33344455566",
            "nome": "Camila Duarte",
            "email": "camila.duarte@unesp.br",
            "data_nascimento": "2003-02-10",
            "foto": "https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=150",
            "bio": "Biologia. Apaixonada por leitura, botânica e microscopia.",
            "cartoes": [],
            "criado_em": agora - timedelta(days=45)
        },
        {
            "cpf": "44455566677",
            "nome": "Daniel Moreira",
            "email": "daniel.moreira@unesp.br",
            "data_nascimento": "1998-08-30",
            "foto": None,
            "bio": "Pós-graduando em Física de Materiais.",
            "cartoes": [],
            "criado_em": agora - timedelta(days=120)
        }
    ]
    db.usuarios.insert_many(usuarios_dados)

    print("Inserindo anúncios NoSQL completos (com itens embutidos, fotos e tags)...")
    anuncios_dados = [
        {
            "id_anuncio": 1,
            "titulo": "Cálculo Volume 1 - James Stewart (8ª Ed.)",
            "descricao": "Livro em excelente estado, com pouquíssimos grifos a lápis. Ideal para Cálculo I e II.",
            "preco": 95.0,
            "tipo": "Venda",
            "status": "Vendido",
            "data_hora_publicacao": agora - timedelta(days=25),
            "vendedor": {"cpf": "11122233344", "nome": "Ana Clara Silva"},
            "item": {
                "id_item": 1,
                "nome": "Livro Cálculo Vol 1",
                "marca": "Cengage",
                "descricao": "Capa brochura, edição em português.",
                "estado": "Quase Novo",
                "reestocavel": False,
                "categoria": "Livros Didáticos",
                "tags": ["calculo", "exatas", "engenharia", "matematica"]
            },
            "emprestimo": None,
            "fotos": ["https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?w=600"],
            "comentarios": [
                {
                    "id_comentario": 1,
                    "cpf_comentador": "22233344455",
                    "nome": "Bruno Henrique Santos",
                    "texto": "Ainda disponível para entrega no câmpus?",
                    "data_hora": agora - timedelta(days=24)
                }
            ]
        },
        {
            "id_anuncio": 2,
            "titulo": "Calculadora Científica Casio fx-82MS",
            "descricao": "Calculadora clássica para provas de física e estatística. Bateria nova.",
            "preco": 45.0,
            "tipo": "Venda",
            "status": "Disponível",
            "data_hora_publicacao": agora - timedelta(days=15),
            "vendedor": {"cpf": "22233344455", "nome": "Bruno Henrique Santos"},
            "item": {
                "id_item": 2,
                "nome": "Casio fx-82MS",
                "marca": "Casio",
                "descricao": "240 funções, display de 2 linhas.",
                "estado": "Usado",
                "reestocavel": False,
                "categoria": "Calculadoras e Acessórios",
                "tags": ["calculadora", "casio", "exatas", "estatistica"]
            },
            "emprestimo": None,
            "fotos": ["https://images.unsplash.com/photo-1594980596870-8aa52a78d8cd?w=600"],
            "comentarios": []
        },
        {
            "id_anuncio": 3,
            "titulo": "Jaleco Branco Manga Longa Oxford Unissex Tam M",
            "descricao": "Jaleco para aulas de laboratório em química e biologia. Usado um único semestre.",
            "preco": 40.0,
            "tipo": "Venda",
            "status": "Disponível",
            "data_hora_publicacao": agora - timedelta(days=8),
            "vendedor": {"cpf": "33344455566", "nome": "Camila Duarte"},
            "item": {
                "id_item": 3,
                "nome": "Jaleco Oxford Branco",
                "marca": "Doctor Uniforms",
                "descricao": "Tecido gabardine/oxford resistente.",
                "estado": "Quase Novo",
                "reestocavel": False,
                "categoria": "Roupas Acadêmicas / Jalecos",
                "tags": ["jaleco", "biologia", "quimica", "laboratorio"]
            },
            "emprestimo": None,
            "fotos": ["https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=600"],
            "comentarios": [
                {
                    "id_comentario": 2,
                    "cpf_comentador": "11122233344",
                    "nome": "Ana Clara Silva",
                    "texto": "Possui bolsos frontais?",
                    "data_hora": agora - timedelta(days=7)
                }
            ]
        },
        {
            "id_anuncio": 4,
            "titulo": "Kit de Réguas e Esquadros Trident para Desenho Técnico",
            "descricao": "Esquadro 45°, 60°, transferidor e régua de 30cm. Disponível para empréstimo semanal.",
            "preco": 10.0,
            "tipo": "Empréstimo",
            "status": "Disponível",
            "data_hora_publicacao": agora - timedelta(days=4),
            "vendedor": {"cpf": "11122233344", "nome": "Ana Clara Silva"},
            "item": {
                "id_item": 4,
                "nome": "Kit Trident Acrílico",
                "marca": "Trident",
                "descricao": "Acrílico cristal resistente.",
                "estado": "Usado",
                "reestocavel": False,
                "categoria": "Instrumentos e Materiais de Desenho",
                "tags": ["desenho", "esquadro", "trident", "arquitetura"]
            },
            "emprestimo": {"prazo": 15},
            "fotos": ["https://images.unsplash.com/photo-1581291518857-4e27b48ff24e?w=600"],
            "comentarios": []
        },
        {
            "id_anuncio": 5,
            "titulo": "Teclado Mecânico Compacto Switch Blue",
            "descricao": "Teclado mecânico USB-C ideal para programação e jogos. Excelente digitação.",
            "preco": 130.0,
            "tipo": "Venda",
            "status": "Disponível",
            "data_hora_publicacao": agora - timedelta(days=2),
            "vendedor": {"cpf": "22233344455", "nome": "Bruno Henrique Santos"},
            "item": {
                "id_item": 5,
                "nome": "Teclado Redragon Kumara",
                "marca": "Redragon",
                "descricao": "Teclado TKL ABNT2 com iluminação vermelha.",
                "estado": "Quase Novo",
                "reestocavel": False,
                "categoria": "Informática e Peças",
                "tags": ["teclado", "mecanico", "informatica", "programacao"]
            },
            "emprestimo": None,
            "fotos": ["https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=600"],
            "comentarios": []
        }
    ]
    db.anuncios.insert_many(anuncios_dados)

    print("Inserindo transações com pagamentos, entregas e avaliações embutidas...")
    transacoes_dados = [
        {
            "id_transacao": 1,
            "id_anuncio": 1,
            "titulo_anuncio": "Cálculo Volume 1 - James Stewart (8ª Ed.)",
            "tipo_anuncio": "Venda",
            "valor": 95.0,
            "status": "Concluída",
            "data_hora": agora - timedelta(days=23),
            "comprador": {"cpf": "22233344455", "nome": "Bruno Henrique Santos"},
            "vendedor": {"cpf": "11122233344", "nome": "Ana Clara Silva"},
            "pagamento": {
                "metodo": "Pix",
                "status": "Pago",
                "valor": 95.0,
                "data_hora_pagamento": agora - timedelta(days=23, hours=1)
            },
            "entrega": {
                "metodo": "Retirada em mãos",
                "status": "Recebido",
                "data_hora_envio": agora - timedelta(days=22),
                "data_recebimento": agora - timedelta(days=22, hours=3)
            },
            "avaliacao": {
                "nota": 5.0,
                "cpf_avaliador": "22233344455",
                "data_hora": agora - timedelta(days=21)
            },
            "suportes": []
        }
    ]
    db.transacoes.insert_many(transacoes_dados)

    print("Inserindo mensagens de chat...")
    mensagens_dados = [
        {
            "id_anuncio": 1,
            "cpf_remetente": "22233344455",
            "cpf_destinatario": "11122233344",
            "texto": "Oi Ana! Consigo retirar o livro com você amanhã no prédio central?",
            "data_hora": agora - timedelta(days=23, hours=3)
        },
        {
            "id_anuncio": 1,
            "cpf_remetente": "11122233344",
            "cpf_destinatario": "22233344455",
            "texto": "Oi Bruno! Sim, estarei por lá por volta das 14h.",
            "data_hora": agora - timedelta(days=23, hours=2)
        }
    ]
    db.mensagens.insert_many(mensagens_dados)

    print("Configurando sequenciais counters...")
    db.counters.insert_many([
        {"_id": "id_anuncio", "seq": 5},
        {"_id": "id_transacao", "seq": 1},
        {"_id": "id_comentario", "seq": 2},
        {"_id": "id_suporte", "seq": 0}
    ])

    print("Criando índices NoSQL otimizados...")
    db.usuarios.create_index("cpf", unique=True)
    db.usuarios.create_index("email", unique=True)
    db.anuncios.create_index("id_anuncio", unique=True)
    db.anuncios.create_index([("status", 1), ("preco", 1)])
    db.anuncios.create_index("item.categoria")
    db.anuncios.create_index("item.tags")
    db.anuncios.create_index("vendedor.cpf")
    db.transacoes.create_index("id_transacao", unique=True)
    db.transacoes.create_index("comprador.cpf")
    db.transacoes.create_index("vendedor.cpf")
    db.mensagens.create_index([("id_anuncio", 1), ("cpf_remetente", 1), ("cpf_destinatario", 1)])

    print("Carga inicial e seed NoSQL concluídos com sucesso!")

if __name__ == "__main__":
    try:
        client, db = get_connection()
        popular_banco(db)
        client.close()
    except Exception as e:
        print(f"Erro durante o seed: {e}")
        sys.exit(1)
