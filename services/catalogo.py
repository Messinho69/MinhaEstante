# -*- coding: utf-8 -*-
"""
Serviço de integração com a API do Google Books.

Utiliza a API pública do Google Books para buscar informações de livros
e preencher automaticamente os campos do formulário de novo item.
"""
import requests
from flask import Blueprint, jsonify, request, current_app
from flask_login import login_required

catalogo_bp = Blueprint('catalogo', __name__)


def buscar_livros_google(query, max_resultados=10):
    """
    Consulta a API do Google Books e retorna uma lista de resultados formatados.

    Args:
        query: Termo de busca (título, autor, ISBN, etc.)
        max_resultados: Número máximo de resultados a retornar.

    Returns:
        Lista de dicionários com os dados dos livros encontrados.
    """
    api_url = current_app.config.get('GOOGLE_BOOKS_API_URL',
                                     'https://www.googleapis.com/books/v1/volumes')
    api_key = current_app.config.get('GOOGLE_BOOKS_API_KEY', '')

    params = {
        'q': query,
        'maxResults': min(max_resultados, 40),
        'langRestrict': 'pt',
    }

    # Adicionar chave de API se configurada
    if api_key:
        params['key'] = api_key

    try:
        resposta = requests.get(api_url, params=params, timeout=10)
        resposta.raise_for_status()
        dados = resposta.json()
    except requests.exceptions.Timeout:
        return {'erro': 'A busca demorou demais. Tente novamente.'}
    except requests.exceptions.ConnectionError:
        return {'erro': 'Não foi possível conectar à API do Google Books.'}
    except requests.exceptions.HTTPError as e:
        return {'erro': f'Erro na API: {e.response.status_code}'}
    except Exception:
        return {'erro': 'Erro inesperado ao buscar livros.'}

    # Se não houver resultados
    total = dados.get('totalItems', 0)
    if total == 0 or 'items' not in dados:
        return []

    # Formatar os resultados
    resultados = []
    for item in dados['items']:
        info = item.get('volumeInfo', {})

        # Extrair a URL da capa (preferir thumbnail maior)
        imagens = info.get('imageLinks', {})
        capa = imagens.get('thumbnail', imagens.get('smallThumbnail', ''))
        # Converter http para https se necessário
        if capa.startswith('http://'):
            capa = capa.replace('http://', 'https://', 1)

        # Extrair ano de publicação
        data_pub = info.get('publishedDate', '')
        ano = None
        if data_pub:
            try:
                ano = int(data_pub[:4])
            except (ValueError, IndexError):
                pass

        resultados.append({
            'titulo': info.get('title', 'Sem título'),
            'autor': ', '.join(info.get('authors', [])),
            'editora': info.get('publisher', ''),
            'sinopse': info.get('description', ''),
            'capa_url': capa,
            'ano_publicacao': ano,
            'total_unidades': info.get('pageCount'),
        })

    return resultados


@catalogo_bp.route('/api/buscar-livros')
@login_required
def api_buscar_livros():
    """
    Endpoint JSON para buscar livros na API do Google Books.
    Parâmetro de query: ?q=termo+de+busca
    """
    query = request.args.get('q', '').strip()

    if not query:
        return jsonify({'erro': 'Informe um termo de busca.'}), 400

    resultado = buscar_livros_google(query)

    # Se retornou um dicionário com erro
    if isinstance(resultado, dict) and 'erro' in resultado:
        return jsonify(resultado), 502

    return jsonify({'resultados': resultado})
