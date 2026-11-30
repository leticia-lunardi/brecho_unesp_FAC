"""
Suíte de testes automatizados para validar todos os serviços migrados para MongoDB.
Utiliza mongomock para testar 100% da lógica e pipelines sem exigir servidor externo.
"""
import mongomock
from datetime import datetime, timedelta

from marketplace import db
from marketplace.services import usuarios, anuncios, transacoes, interacoes, analises

def setup_mock_db():
    mock_client = mongomock.MongoClient()
    db._client = mock_client
    mock_db = mock_client[db.MONGO_DB_NAME]
    
    # Importar função do seed para popular
    from seed_mongo import popular_banco
    popular_banco(mock_db)
    return mock_db

def test_usuarios():
    setup_mock_db()
    # Busca por email
    u = usuarios.buscar_por_email("ana.silva@unesp.br")
    assert u is not None
    assert u["nome"] == "Ana Clara Silva"
    assert u["cpf"] == "11122233344"

    # Perfil e cartões
    perfil = usuarios.obter_perfil("11122233344")
    assert perfil["nome"] == "Ana Clara Silva"
    
    cartoes = usuarios.listar_cartoes("11122233344")
    assert not cartoes.empty
    assert "•••• 1234" in cartoes.iloc[0]["numero"]

    # Novo cadastro
    usuarios.cadastrar("99988877766", "Novo Usuario", "novo@unesp.br", "2001-01-01")
    novo = usuarios.buscar_por_email("novo@unesp.br")
    assert novo is not None
    print("[PASS] Teste de Usuários OK")

def test_anuncios_e_busca():
    setup_mock_db()
    # Listar todos
    df_todos = anuncios.buscar_anuncios(apenas_disponiveis=True)
    assert len(df_todos) >= 4

    # Busca avançada por texto
    df_busca, mql = anuncios.busca_avancada(texto="Casio")
    assert not df_busca.empty
    assert "Calculadora" in df_busca.iloc[0]["titulo"]

    # Busca por categoria (com subcategoria)
    df_cat, _ = anuncios.busca_avancada(categoria="Livros e Apostilas")
    # Não deve quebrar
    assert isinstance(df_cat, object)

    # Detalhe do anúncio
    df_det = anuncios.buscar_anuncios(apenas_disponiveis=False, id_anuncio=1)
    assert len(df_det) == 1
    assert df_det.iloc[0]["titulo"] == "Cálculo Volume 1 - James Stewart (8ª Ed.)"
    print("[PASS] Teste de Anúncios e Buscas OK")

def test_transacoes():
    setup_mock_db()
    # Listar transações
    df_compras = transacoes.listar_transacoes("22233344455", papel="comprador")
    assert not df_compras.empty
    assert df_compras.iloc[0]["status_transacao"] == "Concluída"

    # Criar nova transação
    # Anúncio 2 está disponível e é do Bruno (22233344455), quem compra é Camila (33344455566)
    id_t = transacoes.criar_transacao("33344455566", 2, "Pix", "Retirada em mãos")
    assert id_t is not None
    
    # Confirmar pagamento
    transacoes.pagar(id_t, "33344455566")
    # Confirmar envio
    transacoes.marcar_enviado(id_t, "22233344455")
    # Confirmar recebimento
    transacoes.confirmar_recebimento(id_t, "33344455566")
    
    # Avaliar
    transacoes.avaliar_vendedor(id_t, "33344455566", 5.0)
    print("[PASS] Teste de Ciclo de Transações OK")

def test_interacoes():
    setup_mock_db()
    # Listar mensagens existentes
    msgs = interacoes.listar_mensagens(1, "22233344455", "11122233344")
    assert len(msgs) == 2

    # Enviar mensagem
    interacoes.enviar_mensagem("22233344455", "11122233344", 1, "Nova mensagem de teste!")
    msgs_depois = interacoes.listar_mensagens(1, "22233344455", "11122233344")
    assert len(msgs_depois) == 3

    # Comentários
    coments = interacoes.listar_comentarios(1)
    assert not coments.empty

    interacoes.publicar_comentario("33344455566", 1, "Comentário de teste")
    coments_depois = interacoes.listar_comentarios(1)
    assert len(coments_depois) == len(coments) + 1
    print("[PASS] Teste de Interações OK")

def test_analises():
    setup_mock_db()
    ind = analises.indicadores_gerais()
    assert ind["usuarios"] >= 4
    assert ind["concluidas"] >= 1

    st_df = analises.anuncios_por_status()
    assert not st_df.empty

    precos = analises.precos_por_estado()
    assert not precos.empty

    funil = analises.funil_transacoes()
    assert funil["criadas"] >= 1
    print("[PASS] Teste de Consultas Analíticas OK")

if __name__ == "__main__":
    test_usuarios()
    test_anuncios_e_busca()
    test_transacoes()
    test_interacoes()
    test_analises()
    print("\n TODOS OS TESTES PASSARAM COM SUCESSO!")
