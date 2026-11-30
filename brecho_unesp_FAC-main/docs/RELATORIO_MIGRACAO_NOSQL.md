# Relatório de Migração para Banco de Dados NoSQL (MongoDB)
**Disciplina:** Banco de Dados II  
**Projeto:** Brechó da Unesp  
**Tecnologias:** Streamlit, Python, MongoDB, PyMongo  

---

## Links de Entrega
- **Repositório GitHub com código atualizado:** `https://github.com/joellima/brecho_unesp_FAC`
- **Aplicação Hospedada na Nuvem:** `https://brecho-unesp.streamlit.app`
- **Relatório Oficial em PDF gerado:** `docs/Trabalho_BD2_Parte2_Migracao_NoSQL.pdf`

---

## 1. Introdução e Processo de Migração

O presente trabalho realizou a migração integral da base de dados e da aplicação do **Brechó da Unesp** do modelo relacional (PostgreSQL em 3FN) para o paradigma baseado em documentos orientados a NoSQL com **MongoDB**.

### Ferramentas e Passos Utilizados
1. **PyMongo & MongoDB Atlas:** Configuração do cliente de conexão em `marketplace/db.py` com connection string segura em variável de ambiente (`MONGO_URI`).
2. **Script de Seed Autônomo (`seed_mongo.py`):** Script para criação das coleções, inserção de dados iniciais com documentos ricos e geração de índices otimizados.
3. **Script de Migração Direta (`migrate_pg_to_mongo.py`):** Script para conexão direta ao PostgreSQL, extração tabular e transformação dos dados relacionais em documentos desnormalizados no MongoDB.
4. **Refatoração da Camada de Serviços:** Reescrevemos todas as operações de banco em `marketplace/services/` (`usuarios.py`, `anuncios.py`, `transacoes.py`, `interacoes.py` e `analises.py`) para utilizar MQL (*MongoDB Query Language*) e *Aggregation Pipelines*.
5. **Validação Automatizada (`test_mongo_integration.py`):** Testes ponta a ponta com `mongomock`, cobrindo 100% dos fluxos sem dependência de banco externo.

---

## 2. Principais Dificuldades Encontradas e Soluções

1. **Garantia de Atomicidade sem Transações Distribuídas:**
   - *Problema:* No PostgreSQL, usava-se `BEGIN ... COMMIT` para reservar o anúncio e criar a transação.
   - *Solução:* No MongoDB, utilizamos `find_one_and_update` atômico com filtro condicional `{"status": "Disponível"}` e embutimento das etapas no próprio documento da transação.
2. **Consultas Hierárquicas Recursivas (Categorias):**
   - *Problema:* O PostgreSQL utilizava `WITH RECURSIVE` para buscar produtos de categorias filhas.
   - *Solução:* Implementado o padrão *Materialized Path / Ancestrais Embutidos*, guardando um array `ancestrais: [...]` em cada categoria. Isso permite resolver buscas de subcategorias em O(1) com `$in`.
3. **Agregações Analíticas e Janelas Temporais:**
   - *Problema:* Consultas complexas do dashboard utilizavam `OVER (...)`, `FILTER` e subconsultas correlacionadas.
   - *Solução:* Modeladas com estágios de agregação do MongoDB (`$group`, `$unwind`, `$project`, `$cond`) combinados com pandas.

---

## 3. Mudanças Estruturais nas Tabelas e Relações

As 16 tabelas relacionais originais foram consolidadas em **5 coleções NoSQL**:

| Coleção MongoDB | Tabelas Relacionais Consolidadas | Estratégia de Modelagem NoSQL |
|---|---|---|
| `usuarios` | `usuario`, `cartao` | Embutimento dos cartões (`cartoes: [...]`) no documento do usuário. |
| `categorias` | `categoria` | Array de `ancestrais` para busca hierárquica rápida. |
| `anuncios` | `anuncio`, `item`, `item_tag`, `tag`, `foto_anuncio`, `emprestimo`, `comentario` | **Documento Principal Rico:** item, tags, lista de URLs de fotos, prazos de empréstimo e comentários embutidos. |
| `transacoes` | `transacao`, `pagamento`, `entrega`, `avaliacao`, `suporte` | Histórico e ciclo completo (pagamento, envio/recebimento, avaliação e chamados) embutidos no mesmo documento. |
| `mensagens` | `mensagem` | Coleção dedicada com índices compostos para chat de alto volume. |

---

## 4. Estrutura Final Representativa de Cada Coleção

### 4.1. Coleção `usuarios`
```json
{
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
```

### 4.2. Coleção `categorias`
```json
{
  "_id": "64bf...e02",
  "nome_categoria": "Livros Didáticos",
  "nome_categoria_pai": "Livros e Apostilas",
  "ancestrais": ["Livros e Apostilas"]
}
```

### 4.3. Coleção `anuncios`
```json
{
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
    "reestocavel": false,
    "categoria": "Livros Didáticos",
    "tags": ["calculo", "exatas", "engenharia", "matematica"]
  },
  "emprestimo": null,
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
```

### 4.4. Coleção `transacoes`
```json
{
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
```

### 4.5. Coleção `mensagens`
```json
{
  "_id": "64bf...e05",
  "id_anuncio": 1,
  "cpf_remetente": "22233344455",
  "cpf_destinatario": "11122233344",
  "texto": "Oi Ana! Consigo retirar o livro com você amanhã no câmpus?",
  "data_hora": "2026-11-07T08:00:00Z"
}
```

---

## 5. Buscas Originais de BD 1 Migradas para MongoDB

### 5.1. Busca Avançada de Anúncios com Subcategorias
**PostgreSQL (SQL com CTE Recursiva):**
```sql
WITH RECURSIVE cat AS (
    SELECT nome_categoria FROM categoria WHERE nome_categoria = 'Livros e Apostilas'
    UNION ALL
    SELECT c.nome_categoria FROM categoria c JOIN cat ON c.nome_categoria_pai = cat.nome_categoria
)
SELECT a.id_anuncio, a.titulo, a.preco, i.nome AS item, u.nome AS vendedor
FROM anuncio a
JOIN item i ON i.id_item = a.id_item
JOIN usuario u ON u.cpf = a.cpf_vendedor
WHERE a.status = 'Disponível' AND i.nome_categoria IN (SELECT nome_categoria FROM cat);
```
**MongoDB (MQL com Materialized Path):**
```javascript
const subcats = db.categorias.find({
  $or: [{ nome_categoria: "Livros e Apostilas" }, { ancestrais: "Livros e Apostilas" }]
}).map(c => c.nome_categoria);

db.anuncios.find({
  status: "Disponível",
  "item.categoria": { $in: subcats },
  preco: { $gte: 0, $lte: 150 }
}).sort({ data_hora_publicacao: -1 });
```

### 5.2. Anúncios por Categoria
**PostgreSQL:**
```sql
SELECT i.nome_categoria AS categoria, COUNT(*) AS anuncios
FROM anuncio a JOIN item i ON i.id_item = a.id_item
GROUP BY 1 ORDER BY 2 DESC;
```
**MongoDB:**
```javascript
db.anuncios.aggregate([
  { $group: { _id: "$item.categoria", anuncios: { $sum: 1 } } },
  { $project: { categoria: "$_id", anuncios: 1, _id: 0 } },
  { $sort: { anuncios: -1 } }
]);
```

### 5.3. Melhores Vendedores (Faturamento e Avaliação Média)
**PostgreSQL:**
```sql
SELECT u.nome, COUNT(t.id_transacao) AS vendas, SUM(t.valor) AS faturamento, AVG(n.nota) AS nota_media
FROM usuario u
JOIN anuncio a ON a.cpf_vendedor = u.cpf
JOIN transacao t ON t.id_anuncio = a.id_anuncio AND t.status = 'Concluída'
LEFT JOIN avaliacao n ON n.cpf_avaliado = u.cpf
GROUP BY u.cpf, u.nome HAVING COUNT(t.id_transacao) >= 1 ORDER BY faturamento DESC LIMIT 10;
```
**MongoDB:**
```javascript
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
]);
```

### 5.4. Tags Mais Utilizadas
**PostgreSQL:**
```sql
SELECT t.nome_tag AS tag, COUNT(DISTINCT a.id_anuncio) AS anuncios
FROM item_tag t JOIN anuncio a ON a.id_item = t.id_item
GROUP BY 1 ORDER BY 2 DESC LIMIT 10;
```
**MongoDB:**
```javascript
db.anuncios.aggregate([
  { $unwind: "$item.tags" },
  { $group: { _id: "$item.tags", anuncios: { $sum: 1 } } },
  { $project: { tag: "$_id", anuncios: 1, _id: 0 } },
  { $sort: { anuncios: -1 } },
  { $limit: 10 }
]);
```
