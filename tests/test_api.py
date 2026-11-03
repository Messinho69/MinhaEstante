# -*- coding: utf-8 -*-
"""
Testes automatizados do módulo de Integração com a API Google Books (RF08).
Casos de Teste: CT30 a CT32.
"""
import requests


def test_ct30_api_busca_com_resultados(auth_client, monkeypatch):
    """CT30: Consulta simulada com sucesso retornando metadados formatados."""
    class RespostaMock:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {
                'totalItems': 1,
                'items': [{
                    'volumeInfo': {
                        'title': 'Duna',
                        'authors': ['Frank Herbert'],
                        'publisher': 'Aleph',
                        'description': 'Epopeia espacial no deserto de Arrakis.',
                        'publishedDate': '1965-08-01',
                        'pageCount': 680,
                        'imageLinks': {
                            'thumbnail': 'http://books.google.com/duna.jpg'
                        }
                    }
                }]
            }

    monkeypatch.setattr(requests, 'get', lambda *args, **kwargs: RespostaMock())

    resposta = auth_client.get('/api/buscar-livros?q=duna')
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert 'resultados' in dados
    assert len(dados['resultados']) == 1
    livro = dados['resultados'][0]
    assert livro['titulo'] == 'Duna'
    assert livro['autor'] == 'Frank Herbert'
    assert livro['ano_publicacao'] == 1965
    assert livro['capa_url'].startswith('https://')  # Sanitização para HTTPS


def test_ct31_api_busca_sem_resultados(auth_client, monkeypatch):
    """CT31: Consulta que não encontra itens na API externa."""
    class RespostaVaziaMock:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {'totalItems': 0}

    monkeypatch.setattr(requests, 'get', lambda *args, **kwargs: RespostaVaziaMock())

    resposta = auth_client.get('/api/buscar-livros?q=termo_inexistente_xyz_123')
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert dados['resultados'] == []


def test_ct32_api_indisponivel_ou_timeout(auth_client, monkeypatch):
    """CT32: Tratamento de exceção de conexão ou timeout na API externa."""
    def mock_falha_conexao(*args, **kwargs):
        raise requests.exceptions.ConnectionError('Servidor do Google Books inacessível')

    monkeypatch.setattr(requests, 'get', mock_falha_conexao)

    resposta = auth_client.get('/api/buscar-livros?q=qualquer')
    assert resposta.status_code == 502
    dados = resposta.get_json()
    assert 'Não foi possível conectar à API' in dados['erro']


def test_api_google_books_429_retorna_limite_de_requisicoes(auth_client, monkeypatch):
    """429 do Google deve chegar ao frontend como limite de requisições."""
    class Resposta429Mock:
        status_code = 429
        headers = {'Retry-After': '60'}

        def json(self):
            return {
                'error': {
                    'message': 'Quota exceeded',
                    'errors': [{'reason': 'rateLimitExceeded'}]
                }
            }

    monkeypatch.setattr(requests, 'get', lambda *args, **kwargs: Resposta429Mock())

    resposta = auth_client.get('/api/buscar-livros?q=teste_429_unico')
    assert resposta.status_code == 429
    assert 'limitando as pesquisas' in resposta.get_json()['erro']
    assert resposta.headers.get('Retry-After') == '60'
