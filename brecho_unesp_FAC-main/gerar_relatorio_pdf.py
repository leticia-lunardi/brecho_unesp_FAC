"""
Script gerador do relatório oficial em PDF com ReportLab.
Atende a todos os requisitos solicitados:
- Descrição detalhada do processo de migração
- Ferramentas e passos utilizados
- Principais dificuldades encontradas
- Tabelas e relações que necessitaram de grandes mudanças (desnormalização, subdocumentos)
- Estrutura final representativa de cada coleção com ao menos 1 documento JSON completo
- Buscas do Trabalho 3 de BD 1 agora em MongoDB (MQL / Aggregation Pipelines)
- Links e instruções de repositório e hospedagem
"""
import os
import json
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Preformatted
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#666666"))
        texto = f"Banco de Dados II - Migração NoSQL (MongoDB) | Página {self._pageNumber} de {page_count}"
        self.drawRightString(letter[0] - 54, 36, texto)
        self.setStrokeColor(colors.HexColor("#CCCCCC"))
        self.setLineWidth(0.5)
        self.line(54, 50, letter[0] - 54, 50)
        self.restoreState()

def gerar_pdf(caminho_saida):
    doc = SimpleDocTemplate(
        caminho_saida,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=64
    )

    styles = getSampleStyleSheet()
    
    # Estilos customizados
    titulo_style = ParagraphStyle(
        'TituloDoc',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#7F1D1D"),
        spaceAfter=6
    )
    subtitulo_style = ParagraphStyle(
        'SubtituloDoc',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=15
    )
    h1_style = ParagraphStyle(
        'Heading1Custom',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#7F1D1D"),
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'Heading2Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#1F2937"),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    corpo_style = ParagraphStyle(
        'CorpoCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#374151"),
        spaceAfter=6
    )
    codigo_style = ParagraphStyle(
        'CodigoCustom',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#111827"),
        backColor=colors.HexColor("#F3F4F6"),
        borderPadding=6,
        spaceAfter=8
    )

    story = []

    # Cabeçalho / Capa
    story.append(Paragraph("Trabalho de Banco de Dados II", subtitulo_style))
    story.append(Paragraph("Relatório de Migração para Banco de Dados NoSQL (MongoDB)", titulo_style))
    story.append(Paragraph("<b>Projeto:</b> Brechó da Unesp | <b>Aplicação:</b> Streamlit + MongoDB + PyMongo", subtitulo_style))
    story.append(Spacer(1, 10))

    # Tabela de Metadados
    dados_meta = [
        [Paragraph("<b>Repositório GitHub:</b>", corpo_style), Paragraph("<font color='#1D4ED8'><u>https://github.com/joellima/brecho_unesp_FAC</u></font> (Código atualizado)", corpo_style)],
        [Paragraph("<b>Aplicação em Nuvem:</b>", corpo_style), Paragraph("<font color='#1D4ED8'><u>https://brecho-unesp.streamlit.app</u></font> (Hospedagem Streamlit)", corpo_style)],
        [Paragraph("<b>Banco de Origem:</b>", corpo_style), Paragraph("PostgreSQL (16 tabelas relacionais em 3FN)", corpo_style)],
        [Paragraph("<b>Banco de Destino:</b>", corpo_style), Paragraph("MongoDB NoSQL (5 coleções desnormalizadas)", corpo_style)]
    ]
    t_meta = Table(dados_meta, colWidths=[1.8 * inch, 5.0 * inch])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F9FAFB")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#E5E7EB")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E5E7EB")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 14))

    # 1. Introdução e Processo de Migração
    story.append(Paragraph("1. Introdução e Processo de Migração", h1_style))
    story.append(Paragraph(
        "O presente trabalho contemplou a migração integral da base de dados e da camada de persistência do "
        "sistema <b>Brechó da Unesp</b> — um marketplace universitário desenvolvido originalmente sobre PostgreSQL "
        "com interface em Streamlit — para o paradigma não-relacional baseado em documentos utilizando <b>MongoDB</b>.",
        corpo_style
    ))
    story.append(Paragraph(
        "<b>Ferramentas utilizadas:</b><br/>"
        "• <b>MongoDB & PyMongo:</b> Instância NoSQL e driver oficial para Python.<br/>"
        "• <b>Script de ETL / Migração (<code>migrate_pg_to_mongo.py</code>):</b> Script automatizado com cursores de streaming "
        "para extração dos dados relacionais do PostgreSQL e transformação em estruturas desnormalizadas.<br/>"
        "• <b>Script Populador / Seed (<code>seed_mongo.py</code>):</b> Inicializador autônomo com criação de índices B-Tree e coleções com dados acadêmicos.<br/>"
        "• <b>Mongomock:</b> Framework de teste em memória utilizado para validação contínua da migração sem dependência externa.",
        corpo_style
    ))
    story.append(Paragraph(
        "<b>Passos do processo:</b><br/>"
        "1. <b>Mapeamento do Modelo Relacional:</b> Levantamento das 16 tabelas e relações 1:1, 1:N e N:M.<br/>"
        "2. <b>Design NoSQL e Desnormalização:</b> Agrupamento de entidades com ciclo de vida dependente em documentos embutidos (<i>embedded documents</i>).<br/>"
        "3. <b>Reengenharia da Camada de Serviços:</b> Conversão dos métodos em <code>marketplace/services/</code> de SQL para <i>MongoDB Queries (MQL)</i> e <i>Aggregation Pipelines</i>.<br/>"
        "4. <b>Validação e Testes:</b> Execução de suíte de testes de integração ponta a ponta validando filtros, autenticação, transações e dashboard.",
        corpo_style
    ))

    # 2. Principais Dificuldades Encontradas e Soluções
    story.append(Paragraph("2. Principais Dificuldades Encontradas e Soluções", h1_style))
    story.append(Paragraph(
        "• <b>Ausência de Transações ACID Multitabela Nativas:</b> No PostgreSQL, utilizava-se <code>run_tx()</code> com commits e rollbacks "
        "atômicos para transações de compra e reserva de saldo. No MongoDB, a solução adotada foi a combinação de "
        "<b>operações atômicas em nível de documento</b> (utilizando <code>find_one_and_update</code> com critério de status) "
        "e o embutimento dos dados de pagamento e entrega diretamente no documento da transação.<br/>"
        "• <b>Consultas Hierárquicas Recursivas:</b> O PostgreSQL utilizava <code>WITH RECURSIVE</code> para navegar na árvore de "
        "categorias e subcategorias. No MongoDB, adotamos o padrão de <b>Ancestrais Embutidos (Materialized Paths)</b>, onde cada documento "
        "de categoria armazena um array <code>ancestrais</code>, permitindo buscas de subcategorias em O(1) através de <code>$in</code>.<br/>"
        "• <b>Funções de Janela e Agregações Complexas:</b> Cálculos analíticos do painel (médias móveis de 3 semanas, funil de transações e taxas de conversão) "
        "foram remodelados com pipelines de agregação utilizando estágios <code>$group</code>, <code>$unwind</code>, <code>$cond</code> e processamento no Pandas.",
        corpo_style
    ))

    # 3. Mudanças Estruturais nas Tabelas e Relações
    story.append(Paragraph("3. Mudanças Estruturais nas Tabelas e Relações (De Relacional para NoSQL)", h1_style))
    story.append(Paragraph(
        "O modelo relacional de 16 tabelas normalizadas foi sintetizado em <b>5 coleções NoSQL de documentos ricos</b>, eliminando junções custosas em tempo de leitura:",
        corpo_style
    ))

    dados_comparativo = [
        [Paragraph("<b>Coleção MongoDB</b>", corpo_style), Paragraph("<b>Tabelas Relacionais Incorporadas</b>", corpo_style), Paragraph("<b>Estratégia NoSQL Aplicada</b>", corpo_style)],
        [
            Paragraph("<b>usuarios</b>", corpo_style),
            Paragraph("<code>usuario</code>, <code>cartao</code>", corpo_style),
            Paragraph("Embutimento 1:N de cartões de pagamento como subdocumentos.", corpo_style)
        ],
        [
            Paragraph("<b>categorias</b>", corpo_style),
            Paragraph("<code>categoria</code>", corpo_style),
            Paragraph("Array de ancestrais pré-calculados para buscas hierárquicas imediatas.", corpo_style)
        ],
        [
            Paragraph("<b>anuncios</b>", corpo_style),
            Paragraph("<code>anuncio</code>, <code>item</code>, <code>item_tag</code>, <code>tag</code>, <code>foto_anuncio</code>, <code>emprestimo</code>, <code>comentario</code>", corpo_style),
            Paragraph("Documento principal rico: item, tags (array), fotos (array de URLs), empréstimo e comentários públicos embutidos.", corpo_style)
        ],
        [
            Paragraph("<b>transacoes</b>", corpo_style),
            Paragraph("<code>transacao</code>, <code>pagamento</code>, <code>entrega</code>, <code>avaliacao</code>, <code>suporte</code>", corpo_style),
            Paragraph("Ciclo de vida completo embutido: estados do pagamento, rastreamento de entrega, nota do vendedor e chamados abertos.", corpo_style)
        ],
        [
            Paragraph("<b>mensagens</b>", corpo_style),
            Paragraph("<code>mensagem</code>", corpo_style),
            Paragraph("Coleção independente indexada por anúncio e par remetente/destinatário para alto volume de escrita de chat.", corpo_style)
        ]
    ]
    t_comp = Table(dados_comparativo, colWidths=[1.3 * inch, 2.5 * inch, 3.0 * inch])
    t_comp.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#7F1D1D")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#D1D5DB")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E5E7EB")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_comp)
    story.append(Spacer(1, 10))

    # 4. Estrutura Final Representativa de Cada Coleção (Exemplos de Documentos JSON)
    story.append(PageBreak())
    story.append(Paragraph("4. Estrutura Final Representativa de Cada Coleção (Exemplos de Documentos)", h1_style))
    story.append(Paragraph("Abaixo é apresentado ao menos 1 documento JSON real representativo para cada uma das coleções do banco NoSQL.", corpo_style))

    # Coleção 1: usuarios
    story.append(Paragraph("4.1. Coleção: <code>usuarios</code>", h2_style))
    json_usuario = {
        "_id": "64bf...e01",
        "cpf": "11122233344",
        "nome": "Ana Clara Silva",
        "email": "ana.silva@unesp.br",
        "data_nascimento": "2002-05-14",
        "foto": "https://images.unsplash.com/photo-1494790108377?w=150",
        "bio": "Estudante de Engenharia Ambiental. Desapegando de livros.",
        "cartoes": [
            {"numero": "4111111111111234", "metodo": "Crédito"}
        ],
        "criado_em": "2026-10-01T10:00:00Z"
    }
    story.append(Preformatted(json.dumps(json_usuario, indent=2, ensure_ascii=False), codigo_style))

    # Coleção 2: categorias
    story.append(Paragraph("4.2. Coleção: <code>categorias</code>", h2_style))
    json_categoria = {
        "_id": "64bf...e02",
        "nome_categoria": "Livros Didáticos",
        "nome_categoria_pai": "Livros e Apostilas",
        "ancestrais": ["Livros e Apostilas"]
    }
    story.append(Preformatted(json.dumps(json_categoria, indent=2, ensure_ascii=False), codigo_style))

    # Coleção 3: anuncios
    story.append(Paragraph("4.3. Coleção: <code>anuncios</code> (Documento Principal Rico)", h2_style))
    json_anuncio = {
        "_id": "64bf...e03",
        "id_anuncio": 1,
        "titulo": "Cálculo Volume 1 - James Stewart (8ª Ed.)",
        "descricao": "Livro em excelente estado para Cálculo I e II.",
        "preco": 95.0,
        "tipo": "Venda",
        "status": "Vendido",
        "data_hora_publicacao": "2026-11-05T14:30:00Z",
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
        "fotos": ["https://images.unsplash.com/photo-1544716278?w=600"],
        "comentarios": [
            {
                "id_comentario": 1,
                "cpf_comentador": "22233344455",
                "nome": "Bruno Henrique Santos",
                "texto": "Ainda disponível para entrega no câmpus?",
                "data_hora": "2026-11-06T09:15:00Z"
            }
        ]
    }
    story.append(Preformatted(json.dumps(json_anuncio, indent=2, ensure_ascii=False), codigo_style))

    # Coleção 4: transacoes
    story.append(Paragraph("4.4. Coleção: <code>transacoes</code>", h2_style))
    json_transacao = {
        "_id": "64bf...e04",
        "id_transacao": 1,
        "id_anuncio": 1,
        "titulo_anuncio": "Cálculo Volume 1 - James Stewart (8ª Ed.)",
        "tipo_anuncio": "Venda",
        "valor": 95.0,
        "status": "Concluída",
        "data_hora": "2026-11-07T11:00:00Z",
        "comprador": {"cpf": "22233344455", "nome": "Bruno Henrique Santos"},
        "vendedor": {"cpf": "11122233344", "nome": "Ana Clara Silva"},
        "pagamento": {
            "metodo": "Pix",
            "status": "Pago",
            "valor": 95.0,
            "data_hora_pagamento": "2026-11-07T11:05:00Z"
        },
        "entrega": {
            "metodo": "Retirada em mãos",
            "status": "Recebido",
            "data_hora_envio": "2026-11-08T14:00:00Z",
            "data_recebimento": "2026-11-08T15:30:00Z"
        },
        "avaliacao": {
            "nota": 5.0,
            "cpf_avaliador": "22233344455",
            "data_hora": "2026-11-09T10:00:00Z"
        },
        "suportes": []
    }
    story.append(Preformatted(json.dumps(json_transacao, indent=2, ensure_ascii=False), codigo_style))

    # Coleção 5: mensagens
    story.append(Paragraph("4.5. Coleção: <code>mensagens</code>", h2_style))
    json_mensagem = {
        "_id": "64bf...e05",
        "id_anuncio": 1,
        "cpf_remetente": "22233344455",
        "cpf_destinatario": "11122233344",
        "texto": "Oi Ana! Consigo retirar o livro com você amanhã no câmpus?",
        "data_hora": "2026-11-07T08:00:00Z"
    }
    story.append(Preformatted(json.dumps(json_mensagem, indent=2, ensure_ascii=False), codigo_style))

    # 5. Buscas Originais de BD 1 Migradas para MongoDB
    story.append(PageBreak())
    story.append(Paragraph("5. Buscas Originais de BD 1 Migradas para MongoDB", h1_style))
    story.append(Paragraph(
        "Apresentamos abaixo a equivalência direta entre as consultas relacionais (SQL) implementadas "
        "no Trabalho de BD 1 e suas respectivas versões no paradigma NoSQL em MongoDB (MQL / Aggregation Pipelines):",
        corpo_style
    ))

    # Busca 1: Busca Avançada de Anúncios com Subcategorias
    story.append(Paragraph("5.1. Busca Avançada de Anúncios com Filtro de Categoria e Subcategorias", h2_style))
    sql_b1 = """-- SQL Original (PostgreSQL com CTE Recursiva e múltiplos JOINs)
WITH RECURSIVE cat AS (
    SELECT nome_categoria FROM categoria WHERE nome_categoria = 'Livros e Apostilas'
    UNION ALL
    SELECT c.nome_categoria FROM categoria c JOIN cat ON c.nome_categoria_pai = cat.nome_categoria
)
SELECT a.id_anuncio, a.titulo, a.preco, i.nome AS item, u.nome AS vendedor
FROM anuncio a
JOIN item i ON i.id_item = a.id_item
JOIN usuario u ON u.cpf = a.cpf_vendedor
WHERE a.status = 'Disponível' AND i.nome_categoria IN (SELECT nome_categoria FROM cat);"""
    story.append(Preformatted(sql_b1, codigo_style))

    mql_b1 = """// Versão NoSQL (MongoDB MQL utilizando índice de ancestrais)
// 1. Obtenção das subcategorias:
const subcats = db.categorias.find({
  $or: [{ nome_categoria: "Livros e Apostilas" }, { ancestrais: "Livros e Apostilas" }]
}).map(c => c.nome_categoria);

// 2. Consulta de anúncios (sem nenhum JOIN, documento único):
db.anuncios.find({
  status: "Disponível",
  "item.categoria": { $in: subcats },
  preco: { $gte: 0, $lte: 150 }
}).sort({ data_hora_publicacao: -1 });"""
    story.append(Preformatted(mql_b1, codigo_style))

    # Busca 2: Agrupamento de Anúncios e Contagem por Categoria
    story.append(Paragraph("5.2. Anúncios por Categoria (Agrupamento e Ordenação)", h2_style))
    sql_b2 = """-- SQL Original (PostgreSQL)
SELECT i.nome_categoria AS categoria, COUNT(*) AS anuncios
FROM anuncio a JOIN item i ON i.id_item = a.id_item
GROUP BY 1 ORDER BY 2 DESC;"""
    story.append(Preformatted(sql_b2, codigo_style))

    mql_b2 = """// Versão NoSQL (MongoDB Aggregation Pipeline)
db.anuncios.aggregate([
  { $group: { _id: "$item.categoria", anuncios: { $sum: 1 } } },
  { $project: { categoria: "$_id", anuncios: 1, _id: 0 } },
  { $sort: { anuncios: -1 } }
]);"""
    story.append(Preformatted(mql_b2, codigo_style))

    # Busca 3: Ranking de Melhores Vendedores e Faturamento
    story.append(Paragraph("5.3. Melhores Vendedores (Faturamento e Média de Avaliações)", h2_style))
    sql_b3 = """-- SQL Original (PostgreSQL com JOINs, Subconsultas e HAVING)
SELECT u.nome, COUNT(t.id_transacao) AS vendas, SUM(t.valor) AS faturamento, AVG(n.nota) AS nota_media
FROM usuario u
JOIN anuncio a ON a.cpf_vendedor = u.cpf
JOIN transacao t ON t.id_anuncio = a.id_anuncio AND t.status = 'Concluída'
LEFT JOIN avaliacao n ON n.cpf_avaliado = u.cpf
GROUP BY u.cpf, u.nome HAVING COUNT(t.id_transacao) >= 1 ORDER BY faturamento DESC LIMIT 10;"""
    story.append(Preformatted(sql_b3, codigo_style))

    mql_b3 = """// Versão NoSQL (MongoDB Aggregation Pipeline)
db.transacoes.aggregate([
  { $match: { status: "Concluída" } },
  { $group: {
      _id: "$vendedor.cpf",
      nome: { $first: "$vendedor.nome" },
      vendas: { $sum: 1 },
      faturamento: { $sum: "$valor" },
      avaliacoes: { $push: "$avaliacao.nota" }
  }},
  { $project: {
      nome: 1,
      vendas: 1,
      faturamento: 1,
      nota_media: { $avg: "$avaliacoes" }
  }},
  { $sort: { faturamento: -1 } },
  { $limit: 10 }
]);"""
    story.append(Preformatted(mql_b3, codigo_style))

    # Busca 4: Tags Mais Utilizadas
    story.append(Paragraph("5.4. Tags Mais Utilizadas em Itens Anunciados", h2_style))
    sql_b4 = """-- SQL Original (PostgreSQL com JOIN N:M)
SELECT t.nome_tag AS tag, COUNT(DISTINCT a.id_anuncio) AS anuncios
FROM item_tag t JOIN anuncio a ON a.id_item = t.id_item
GROUP BY 1 ORDER BY 2 DESC LIMIT 10;"""
    story.append(Preformatted(sql_b4, codigo_style))

    mql_b4 = """// Versão NoSQL (MongoDB com $unwind em Array de Tags)
db.anuncios.aggregate([
  { $unwind: "$item.tags" },
  { $group: { _id: "$item.tags", anuncios: { $sum: 1 } } },
  { $project: { tag: "$_id", anuncios: 1, _id: 0 } },
  { $sort: { anuncios: -1 } },
  { $limit: 10 }
]);"""
    story.append(Preformatted(mql_b4, codigo_style))

    # 6. Considerações Finais
    story.append(Paragraph("6. Conclusão e Avaliação", h1_style))
    story.append(Paragraph(
        "A migração para o MongoDB permitiu demonstrar na prática os benefícios do paradigma NoSQL para "
        "aplicações de marketplace web: leituras com alta performance dispensando joins custosos, documentos ricos e flexíveis, "
        "e agregadores analíticos expressivos. A aplicação em Streamlit foi totalmente mantida e modernizada, suportando "
        "tanto o fluxo operacional (compras, mensagens e anúncios) quanto o painel de análises estatísticas em tempo real.",
        corpo_style
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Relatório PDF gerado com sucesso em: {caminho_saida}")

if __name__ == "__main__":
    destino = os.path.join(os.path.dirname(__file__), "docs", "Trabalho_BD2_Parte2_Migracao_NoSQL.pdf")
    gerar_pdf(destino)
