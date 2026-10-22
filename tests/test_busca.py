# -*- coding: utf-8 -*-
"""
Testes automatizados do módulo de Busca e Filtros (RF07).
Casos de Teste: CT27 a CT29.
"""
from models.item import Item, RegistroLeitura
from models import db


def test_ct27_busca_por_titulo(auth_client, app, usuario_teste):
    """CT27: Busca textual por correspondência parcial no título."""
    with app.app_context():
        i1 = Item(usuario_id=usuario_teste, titulo='Star Wars: Herdeiro do Império', tipo='livro')
        i2 = Item(usuario_id=usuario_teste, titulo='Star Trek: Destiny', tipo='livro')
        i3 = Item(usuario_id=usuario_teste, titulo='O Hobbit', tipo='livro')
        db.session.add_all([i1, i2, i3])
        db.session.commit()

    resposta = auth_client.get('/colecao?busca=Star')
    assert resposta.status_code == 200
    assert 'Star Wars'.encode('utf-8') in resposta.data
    assert 'Star Trek'.encode('utf-8') in resposta.data
    assert 'O Hobbit'.encode('utf-8') not in resposta.data


def test_ct28_filtro_por_tipo(auth_client, app, usuario_teste):
    """CT28: Filtragem de itens por tipo específico (HQ, livro, série)."""
    with app.app_context():
        i1 = Item(usuario_id=usuario_teste, titulo='Demolidor: A Queda de Murdock', tipo='HQ')
        i2 = Item(usuario_id=usuario_teste, titulo='Fundação', tipo='livro')
        db.session.add_all([i1, i2])
        db.session.commit()

    resposta = auth_client.get('/colecao?tipo=HQ')
    assert resposta.status_code == 200
    assert 'Demolidor'.encode('utf-8') in resposta.data
    assert 'Fundação'.encode('utf-8') not in resposta.data


def test_ct29_filtro_por_status(auth_client, app, usuario_teste):
    """CT29: Filtragem de itens pelo status do registro de leitura."""
    with app.app_context():
        i1 = Item(usuario_id=usuario_teste, titulo='Livro Concluído', tipo='livro')
        i2 = Item(usuario_id=usuario_teste, titulo='Livro Na Fila', tipo='livro')
        db.session.add_all([i1, i2])
        db.session.flush()

        r1 = RegistroLeitura(item_id=i1.id, status='lido')
        r2 = RegistroLeitura(item_id=i2.id, status='quero_ler')
        db.session.add_all([r1, r2])
        db.session.commit()

    resposta = auth_client.get('/colecao?status=lido')
    assert resposta.status_code == 200
    assert 'Livro Concluído'.encode('utf-8') in resposta.data
    assert 'Livro Na Fila'.encode('utf-8') not in resposta.data
