# -*- coding: utf-8 -*-
"""
Serviço de integração com a API do Google Books.

Utiliza a API pública do Google Books para buscar informações de livros
e preencher automaticamente os campos do formulário de novo item.
"""
import hashlib
import logging
import threading
import time

import requests
from flask import Blueprint, jsonify, request, current_app, make_response
from flask_login import login_required, current_user

logger = logging.getLogger(__name__)

# Cache em memória para evitar consultar o Google repetidamente para o mesmo termo.
# Em deploy com vários workers, cada worker mantém seu próprio cache.
_CACHE_TTL = 15 * 60
_cache = {}
_cache_lock = threading.Lock()

catalogo_bp = Blueprint('catalogo', __name__)


def buscar_livros_google(query, max_resultados=10, usuario_id=None):
    """Consulta o Google Books, usando cache e identificação de cota por usuário."""
    api_url = current_app.config.get(
        'GOOGLE_BOOKS_API_URL',
        'https://www.googleapis.com/books/v1/volumes'
    )
    api_key = current_app.config.get('GOOGLE_BOOKS_API_KEY', '')

    termo = ' '.join(query.strip().split())
    cache_key = (termo.casefold(), min(max_resultados, 40))
    agora = time.monotonic()

    with _cache_lock:
        entrada = _cache.get(cache_key)
        if entrada and entrada[0] > agora:
            return entrada[1]
        if entrada:
            _cache.pop(cache_key, None)

    params = {
        'q': termo,
        'maxResults': min(max_resultados, 40),
        'langRestrict': 'pt',
    }
    if api_key:
        params['key'] = api_key

    # A Google recomenda quotaUser para separar limites de taxa por usuário
    # quando uma aplicação no servidor faz chamadas em nome de vários usuários.
    if usuario_id:
        identificador = hashlib.sha256(str(usuario_id).encode('utf-8')).hexdigest()[:32]
        params['quotaUser'] = 'u' + identificador

    try:
        resposta = requests.get(api_url, params=params, timeout=12)
        if resposta.status_code == 429:
            try:
                corpo_erro = resposta.json()
            except ValueError:
                corpo_erro = {}
            erro = corpo_erro.get('error', {}) if isinstance(corpo_erro, dict) else {}
            motivos = [
                item.get('reason', '')
                for item in erro.get('errors', [])
                if isinstance(item, dict)
            ]
            mensagem_google = erro.get('message', '')
            if any('dailyLimitExceeded' in motivo for motivo in motivos):
                mensagem = ('A cota diária do Google Books foi atingida. '
                            'Configure uma chave própria da API no Render ou aguarde a renovação da cota.')
            else:
                mensagem = ('O Google Books está limitando as pesquisas neste momento. '
                            'Aguarde um pouco e tente novamente.')
            logger.warning('Google Books retornou 429. Motivos=%s Mensagem=%s', motivos, mensagem_google)
            return {'erro': mensagem, 'retry_after': resposta.headers.get('Retry-After')}

        resposta.raise_for_status()
        dados = resposta.json()
    except requests.exceptions.Timeout:
        return {'erro': 'A busca demorou demais. Tente novamente.'}
    except requests.exceptions.ConnectionError:
        return {'erro': 'Não foi possível conectar à API do Google Books.'}
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else 500
        logger.warning('Erro HTTP na API Google Books: %s', status)
        return {'erro': f'Erro na API do Google Books: {status}'}
    except (ValueError, requests.exceptions.RequestException):
        logger.exception('Falha ao consultar Google Books')
        return {'erro': 'Não foi possível processar a resposta do catálogo externo.'}
    except Exception:
        logger.exception('Erro inesperado ao consultar Google Books')
        return {'erro': 'Erro inesperado ao buscar livros.'}

    resultados = []
    for item in dados.get('items', []):
        info = item.get('volumeInfo', {})
        imagens = info.get('imageLinks', {})
        capa = imagens.get('thumbnail', imagens.get('smallThumbnail', ''))
        if capa.startswith('http://'):
            capa = capa.replace('http://', 'https://', 1)

        data_pub = info.get('publishedDate', '')
        try:
            ano = int(data_pub[:4]) if data_pub else None
        except (ValueError, IndexError):
            ano = None

        resultados.append({
            'titulo': info.get('title', 'Sem título'),
            'autor': ', '.join(info.get('authors', [])),
            'editora': info.get('publisher', ''),
            'sinopse': info.get('description', ''),
            'capa_url': capa,
            'ano_publicacao': ano,
            'total_unidades': info.get('pageCount'),
        })

    # Cacheia também buscas sem resultados para evitar chamadas repetidas.
    with _cache_lock:
        # Evita crescimento ilimitado do cache em serviços que recebem muitas buscas diferentes.
        if len(_cache) >= 500:
            instante = time.monotonic()
            expiradas = [chave for chave, valor in _cache.items() if valor[0] <= instante]
            for chave in expiradas:
                _cache.pop(chave, None)
            if len(_cache) >= 500:
                _cache.pop(next(iter(_cache)))
        _cache[cache_key] = (time.monotonic() + _CACHE_TTL, resultados)
    return resultados


@catalogo_bp.route('/api/buscar-livros')
@login_required
def api_buscar_livros():
    """Endpoint JSON para buscar livros na API do Google Books."""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'erro': 'Informe um termo de busca.'}), 400
    if len(query) > 160:
        return jsonify({'erro': 'A pesquisa deve ter no máximo 160 caracteres.'}), 400

    resultado = buscar_livros_google(query, usuario_id=current_user.get_id())
    if isinstance(resultado, dict) and 'erro' in resultado:
        status = 429 if resultado.get('retry_after') is not None or 'Google Books está limitando' in resultado['erro'] or 'cota diária' in resultado['erro'] else 502
        resposta = make_response(jsonify(resultado), status)
        if resultado.get('retry_after'):
            resposta.headers['Retry-After'] = resultado['retry_after']
        return resposta

    return jsonify({'resultados': resultado})
