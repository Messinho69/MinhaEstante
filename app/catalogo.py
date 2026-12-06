"""Busca de obras no catálogo externo, usada no cadastro de itens (RF08)."""

from flask import Blueprint, current_app, g, jsonify, request

from . import limite
from .services.catalogo import CatalogoIndisponivel, obter_catalogo

bp = Blueprint("catalogo", __name__)

TERMO_MINIMO = 2
TERMO_MAXIMO = 200


@bp.route("/catalogo/buscar")
def buscar():
    """Devolve JSON: {"resultados": [...]} ou {"erro": "..."} com o código HTTP adequado."""
    if g.usuario is None:
        return jsonify(erro="Entre na sua conta para buscar no catálogo."), 401

    termo = request.args.get("q", "").strip()[:TERMO_MAXIMO]
    if len(termo) < TERMO_MINIMO:
        return jsonify(erro=f"Digite pelo menos {TERMO_MINIMO} caracteres."), 400

    # Cada busca vira uma chamada à API externa: limitar protege a cota e o tempo do servidor.
    chave = f"catalogo:{g.usuario['id']}"
    if limite.excedeu(chave, limite.CATALOGO_POR_USUARIO):
        resposta = jsonify(erro="Muitas buscas seguidas. Aguarde um minuto e tente de novo.")
        resposta.status_code = 429
        resposta.headers["Retry-After"] = str(limite.CATALOGO_POR_USUARIO[1])
        return resposta
    limite.registrar(chave)

    try:
        resultados = obter_catalogo().buscar(termo)
    except CatalogoIndisponivel as erro:
        current_app.logger.warning("Catálogo indisponível: %s", erro)
        return (
            jsonify(erro="O catálogo está indisponível agora. Preencha os dados manualmente."),
            503,
        )
    return jsonify(resultados=resultados)
