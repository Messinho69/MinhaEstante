# -*- coding: utf-8 -*-
"""
Testes automatizados do módulo de Listas Personalizadas (RF06).
Casos de Teste: CT23 a CT26.
"""
from models.lista import Lista
from models.item import Item
from models import db


def test_ct23_criar_lista_valida(auth_client, app, usuario_teste):
    """CT23: Criação de lista personalizada com sucesso."""
    resposta = auth_client.post('/listas/nova', data={
        'nome': 'Clássicos da Ficção Científica',
        'descricao': 'Obras essenciais do gênero sci-fi'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'criada com sucesso'.encode('utf-8') in resposta.data

    with app.app_context():
        lista = Lista.query.filter_by(nome='Clássicos da Ficção Científica', usuario_id=usuario_teste).first()
        assert lista is not None
        assert 'sci-fi' in lista.descricao


def test_ct24_adicionar_item_na_lista(auth_client, app, usuario_teste):
    """CT24: Adição de item da coleção a uma lista existente."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Neuromancer', tipo='livro')
        lista = Lista(usuario_id=usuario_teste, nome='Cyberpunk')
        db.session.add_all([item, lista])
        db.session.commit()
        item_id, lista_id = item.id, lista.id

    resposta = auth_client.post(f'/listas/{lista_id}/adicionar', data={'item_id': str(item_id)}, follow_redirects=True)
    assert resposta.status_code == 200

    with app.app_context():
        lista = db.session.get(Lista, lista_id)
        assert lista.itens.count() == 1
        assert lista.itens.first().titulo == 'Neuromancer'


def test_ct25_impedir_item_duplicado_na_mesma_lista(auth_client, app, usuario_teste):
    """CT25: Validação que impede adicionar o mesmo item duas vezes na mesma lista."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Blade Runner', tipo='livro')
        lista = Lista(usuario_id=usuario_teste, nome='Favoritos')
        db.session.add_all([item, lista])
        db.session.flush()
        lista.adicionar_item(item)
        db.session.commit()
        item_id, lista_id = item.id, lista.id

    resposta = auth_client.post(f'/listas/{lista_id}/adicionar', data={'item_id': str(item_id)}, follow_redirects=True)
    assert 'já está na lista'.encode('utf-8') in resposta.data


def test_ct26_remover_item_e_excluir_lista(auth_client, app, usuario_teste):
    """CT26: Remoção de item da lista e exclusão da lista sem apagar o item da coleção."""
    with app.app_context():
        item = Item(usuario_id=usuario_teste, titulo='Item Sobrevivente', tipo='HQ')
        lista = Lista(usuario_id=usuario_teste, nome='Lista Temporária')
        db.session.add_all([item, lista])
        db.session.flush()
        lista.adicionar_item(item)
        db.session.commit()
        item_id, lista_id = item.id, lista.id

    # Remove o item da lista
    auth_client.post(f'/listas/{lista_id}/remover/{item_id}', follow_redirects=True)
    with app.app_context():
        lista = db.session.get(Lista, lista_id)
        assert lista.itens.count() == 0

    # Exclui a lista
    auth_client.post(f'/listas/{lista_id}/excluir', follow_redirects=True)
    with app.app_context():
        assert db.session.get(Lista, lista_id) is None
        # Item deve continuar intacto na coleção geral
        assert db.session.get(Item, item_id) is not None
