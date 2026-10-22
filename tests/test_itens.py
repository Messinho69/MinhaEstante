# -*- coding: utf-8 -*-
"""
Testes automatizados do CRUD de itens, status, progresso e avaliação (RF02 a RF05).
Casos de Teste: CT07 a CT22.
"""
from models.item import Item, RegistroLeitura
from models.usuario import Usuario
from models import db


def test_ct07_cadastrar_item_valido(auth_client, app, usuario_teste):
    """CT07: Cadastro de um livro com criação automática de registro de leitura."""
    resposta = auth_client.post('/item/novo', data={
        'titulo': 'O Senhor dos Anéis',
        'tipo': 'livro',
        'autor': 'J.R.R. Tolkien',
        'editora': 'HarperCollins',
        'ano_publicacao': '1954',
        'total_unidades': '1200',
        'sinopse': 'Uma grande jornada na Terra-média'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'adicionado à sua coleção'.encode('utf-8') in resposta.data

    with app.app_context():
        item = Item.query.filter_by(titulo='O Senhor dos Anéis', usuario_id=usuario_teste).first()
        assert item is not None
        assert item.tipo == 'livro'
        assert item.registro is not None
        assert item.registro.status == 'quero_ler'
        assert item.registro.progresso_atual == 0


def test_ct08_cadastrar_item_sem_titulo(auth_client):
    """CT08: Falha ao cadastrar item sem o campo obrigatório de título."""
    resposta = auth_client.post('/item/novo', data={
        'titulo': '',
        'tipo': 'HQ'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'O título é obrigatório'.encode('utf-8') in resposta.data


def test_ct09_cadastrar_item_tipo_invalido(auth_client):
    """CT09: Falha ao cadastrar item com tipo não permitido."""
    resposta = auth_client.post('/item/novo', data={
        'titulo': 'Item Inválido',
        'tipo': 'podcast'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'Tipo inválido'.encode('utf-8') in resposta.data


def test_ct10_editar_item(auth_client, app, usuario_teste):
    """CT10: Edição bem-sucedida dos dados de um item."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Watchmen V1', tipo='HQ')
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    resposta = auth_client.post(f'/item/{item_id}/editar', data={
        'titulo': 'Watchmen — Edição Definitiva',
        'tipo': 'HQ',
        'autor': 'Alan Moore',
        'ano_publicacao': '1986'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    with app.app_context():
        item_atualizado = Item.query.get(item_id)
        assert item_atualizado.titulo == 'Watchmen — Edição Definitiva'
        assert item_atualizado.autor == 'Alan Moore'


def test_ct11_excluir_item(auth_client, app, usuario_teste):
    """CT11: Exclusão de item com remoção em cascata do registro."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Item Para Excluir', tipo='HQ')
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id)
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    resposta = auth_client.post(f'/item/{item_id}/excluir', follow_redirects=True)
    assert resposta.status_code == 200

    with app.app_context():
        assert Item.query.get(item_id) is None
        assert RegistroLeitura.query.filter_by(item_id=item_id).first() is None


def test_ct12_isolamento_de_usuario(client, app):
    """CT12: Garantir que um usuário não consiga ver ou editar itens de outro."""
    with app.app_context():
        u1 = Usuario(nome='User 1', email='u1@teste.com')
        u1.definir_senha('senha1234')
        u2 = Usuario(nome='User 2', email='u2@teste.com')
        u2.definir_senha('senha1234')
        db.session.add_all([u1, u2])
        db.session.flush()

        item_u1 = Item(usuario_id=u1.id, titulo='Secreto do U1', tipo='livro')
        db.session.add(item_u1)
        db.session.commit()
        item_id = item_u1.id

    # Faz login como User 2
    client.post('/login', data={'email': 'u2@teste.com', 'senha': 'senha1234'})

    # Tenta acessar item do User 1 (deve retornar 404)
    resp = client.get(f'/item/{item_id}')
    assert resp.status_code == 404


def test_ct13_alterar_status_para_lendo(auth_client, app, usuario_teste):
    """CT13: Ao mudar status para 'lendo', registra data_inicio automaticamente."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Duna', tipo='livro')
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id, status='quero_ler')
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    resposta = auth_client.post(f'/item/{item_id}/status', data={'status': 'lendo'}, follow_redirects=True)
    assert resposta.status_code == 200

    with app.app_context():
        item = Item.query.get(item_id)
        assert item.registro.status == 'lendo'
        assert item.registro.data_inicio is not None


def test_ct14_alterar_status_para_lido(auth_client, app, usuario_teste):
    """CT14: Ao marcar como 'lido', preenche data_conclusao e zera restante (100%)."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Sandman', tipo='HQ', total_unidades=75)
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id, status='lendo', progresso_atual=10)
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    auth_client.post(f'/item/{item_id}/status', data={'status': 'lido'}, follow_redirects=True)

    with app.app_context():
        item = Item.query.get(item_id)
        assert item.registro.status == 'lido'
        assert item.registro.data_conclusao is not None
        assert item.registro.progresso_atual == 75


def test_ct15_atualizar_progresso_valido(auth_client, app, usuario_teste):
    """CT15: Atualização de progresso numérico dentro dos limites."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Breaking Bad', tipo='série', total_unidades=62)
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id, status='lendo', progresso_atual=10)
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    auth_client.post(f'/item/{item_id}/progresso', data={'progresso': '35'}, follow_redirects=True)

    with app.app_context():
        item = Item.query.get(item_id)
        assert item.registro.progresso_atual == 35
        assert item.registro.calcular_porcentagem() == 56


def test_ct16_progresso_acima_do_total(auth_client, app, usuario_teste):
    """CT16: Rejeição de progresso superior ao total configurado da obra."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Livro Curto', tipo='livro', total_unidades=100)
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id, status='lendo', progresso_atual=50)
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    resposta = auth_client.post(f'/item/{item_id}/progresso', data={'progresso': '150'}, follow_redirects=True)
    assert 'não pode ser maior que o total'.encode('utf-8') in resposta.data


def test_ct17_progresso_negativo(auth_client, app, usuario_teste):
    """CT17: Rejeição de progresso com valor negativo."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='HQ X', tipo='HQ')
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id, status='lendo', progresso_atual=5)
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    resposta = auth_client.post(f'/item/{item_id}/progresso', data={'progresso': '-3'}, follow_redirects=True)
    assert 'não pode ser negativo'.encode('utf-8') in resposta.data


def test_ct18_avaliacao_nota_e_resenha_validas(auth_client, app, usuario_teste):
    """CT18: Registro de avaliação com nota de 1 a 5 e resenha curta."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='1984', tipo='livro')
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id, status='lido')
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    resposta = auth_client.post(f'/item/{item_id}/avaliar', data={
        'nota': '5',
        'resenha': 'Excelente romance distópico sobre vigilância estatal.'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    with app.app_context():
        item = Item.query.get(item_id)
        assert item.registro.nota == 5
        assert 'distópico' in item.registro.resenha


def test_ct19_avaliacao_nota_invalida(auth_client, app, usuario_teste):
    """CT19: Rejeição de nota fora do intervalo de 1 a 5."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='HQ Y', tipo='HQ')
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id)
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    resposta = auth_client.post(f'/item/{item_id}/avaliar', data={'nota': '7'}, follow_redirects=True)
    assert 'deve estar entre 1 e 5'.encode('utf-8') in resposta.data


def test_ct20_avaliacao_resenha_muito_longa(auth_client, app, usuario_teste):
    """CT20: Rejeição de resenha que ultrapassa o limite de 500 caracteres."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='HQ Z', tipo='HQ')
        db.session.add(item)
        db.session.flush()
        reg = RegistroLeitura(item_id=item.id)
        db.session.add(reg)
        db.session.commit()
        item_id = item.id

    texto_longo = 'A' * 501
    resposta = auth_client.post(f'/item/{item_id}/avaliar', data={'nota': '4', 'resenha': texto_longo}, follow_redirects=True)
    assert 'não pode ultrapassar 500 caracteres'.encode('utf-8') in resposta.data
