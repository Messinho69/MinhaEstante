"""Páginas públicas (sem login): perfil e listas que o dono resolveu compartilhar.

Só aparece o que foi liberado: números, favoritos e listas marcadas como públicas. Status,
notas, resenhas e o restante do acervo continuam privados. Perfil ou lista privados dão 404,
igual a um endereço que não existe.
"""

from flask import Blueprint, abort, render_template

from . import estatisticas
from .db import get_db

bp = Blueprint("publico", __name__)


@bp.route("/u/<token>")
def perfil(token):
    banco = get_db()
    dono = banco.execute(
        "SELECT id, nome FROM usuario WHERE token_publico = ? AND perfil_publico = 1", (token,)
    ).fetchone()
    if dono is None:
        abort(404)
    favoritos = banco.execute(
        "SELECT titulo, autor, tipo, capa_url, obra FROM item WHERE usuario_id = ? AND favorito = 1 "
        "ORDER BY minusculas(titulo)",
        (dono["id"],),
    ).fetchall()
    listas = banco.execute(
        "SELECT l.nome, l.token, COUNT(il.item_id) AS quantidade FROM lista l "
        "LEFT JOIN item_lista il ON il.lista_id = l.id "
        "WHERE l.usuario_id = ? AND l.publica = 1 GROUP BY l.id ORDER BY minusculas(l.nome)",
        (dono["id"],),
    ).fetchall()
    return render_template(
        "publico_perfil.html",
        dono=dono,
        est=estatisticas.calcular(banco, dono["id"]),
        favoritos=favoritos,
        listas=listas,
    )


@bp.route("/l/<token>")
def lista(token):
    banco = get_db()
    lista = banco.execute(
        "SELECT l.id, l.nome, l.descricao, u.nome AS dono, u.token_publico, u.perfil_publico "
        "FROM lista l JOIN usuario u ON u.id = l.usuario_id WHERE l.token = ? AND l.publica = 1",
        (token,),
    ).fetchone()
    if lista is None:
        abort(404)
    itens = banco.execute(
        "SELECT i.titulo, i.autor, i.tipo, i.capa_url, i.obra, il.nota AS nota_guia FROM item i "
        "JOIN item_lista il ON il.item_id = i.id WHERE il.lista_id = ? ORDER BY il.posicao, il.rowid",
        (lista["id"],),
    ).fetchall()
    return render_template("publico_lista.html", lista=lista, itens=itens)
