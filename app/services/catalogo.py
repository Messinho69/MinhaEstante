"""Integração com o catálogo do Google Books (RF08).

O módulo é isolado do resto do sistema: se a API falhar, o cadastro manual
continua funcionando. Outra fonte de catálogo pode ser acrescentada criando
uma classe com o mesmo método ``buscar``.
"""

import html
import re

import requests
from flask import current_app

LIMITE_RESULTADOS = 10
TAGS_HTML = re.compile(r"<[^>]+>")

# Limites iguais aos da validação de itens (app/itens.py) e do esquema do banco.
MAX_TITULO = 200
MAX_AUTOR = 150
MAX_SINOPSE = 3000
MAX_CAPA = 255
MAX_TOTAL = 100000


class CatalogoIndisponivel(Exception):
    """A API externa não respondeu ou devolveu algo inesperado."""


def _limpar(texto):
    """Tira marcas HTML e espaços repetidos (as sinopses do Google vêm com <p>, <br>...)."""
    texto = TAGS_HTML.sub(" ", texto) if isinstance(texto, str) else ""
    return re.sub(r"\s+", " ", html.unescape(texto)).strip()


def _cortar(texto, limite):
    return texto if len(texto) <= limite else texto[:limite].rstrip()


class GoogleBooks:
    """Consulta a API pública de volumes do Google Books."""

    def __init__(self, url, timeout=5, chave=None, sessao=None):
        self.url = url
        self.timeout = timeout
        self.chave = chave
        self.sessao = sessao or requests  # permite trocar por um dublê nos testes

    def buscar(self, titulo, limite=LIMITE_RESULTADOS):
        """Devolve até ``limite`` obras como dicionários prontos para o formulário."""
        titulo = (titulo or "").strip()
        if not titulo:
            return []

        limite = max(1, min(limite, LIMITE_RESULTADOS))
        parametros = {"q": titulo, "maxResults": limite, "printType": "books"}
        if self.chave:
            parametros["key"] = self.chave

        try:
            resposta = self.sessao.get(self.url, params=parametros, timeout=self.timeout)
            resposta.raise_for_status()
            dados = resposta.json()
        except (requests.RequestException, ValueError) as erro:
            # Só o nome do erro vai adiante: a mensagem original traz a URL, e a URL traz a chave.
            raise CatalogoIndisponivel(type(erro).__name__) from erro

        itens = dados.get("items", []) if isinstance(dados, dict) else None
        if not isinstance(itens, list):
            raise CatalogoIndisponivel("resposta inesperada")

        obras = (self._converter(item) for item in itens)
        return [obra for obra in obras if obra][:limite]

    @staticmethod
    def _converter(item):
        info = item.get("volumeInfo") if isinstance(item, dict) else None
        if not isinstance(info, dict):
            return None

        titulo = _limpar(info.get("title"))
        if not titulo:
            return None

        autores = info.get("authors")
        autor = ", ".join(a for a in autores if isinstance(a, str)) if isinstance(autores, list) else ""

        capas = info.get("imageLinks")
        capa = ""
        if isinstance(capas, dict):
            capa = capas.get("thumbnail") or capas.get("smallThumbnail") or ""
        capa = capa.replace("http://", "https://", 1) if isinstance(capa, str) else ""
        if not capa.startswith("https://") or len(capa) > MAX_CAPA:
            capa = ""

        paginas = info.get("pageCount")
        total = paginas if isinstance(paginas, int) and not isinstance(paginas, bool) else None
        if total is not None and not 1 <= total <= MAX_TOTAL:
            total = None

        return {
            "titulo": _cortar(titulo, MAX_TITULO),
            "autor": _cortar(_limpar(autor), MAX_AUTOR),
            "sinopse": _cortar(_limpar(info.get("description")), MAX_SINOPSE),
            "capa_url": capa,
            "total": total,
        }


def obter_catalogo():
    """Catálogo em uso. Os testes trocam por um falso em ``app.config['CATALOGO']``."""
    catalogo = current_app.config.get("CATALOGO")
    if catalogo is not None:
        return catalogo
    return GoogleBooks(
        current_app.config["GOOGLE_BOOKS_URL"],
        timeout=current_app.config["CATALOGO_TIMEOUT"],
        chave=current_app.config.get("GOOGLE_BOOKS_API_KEY"),
    )
