"""Diário de leitura: quando cada item começou e terminou de ser lido."""

from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from . import leituras
from .auth import login_obrigatorio
from .db import get_db, id_valido
from .itens import buscar_item

bp = Blueprint("diario", __name__)

LIMITE_ANOTACAO = 300


def _data(texto):
    try:
        return date.fromisoformat((texto or "").strip())
    except ValueError:
        return None


@bp.route("/diario")
@login_obrigatorio
def index():
    registros = (
        get_db()
        .execute(
            "SELECT l.id, l.inicio, l.fim, l.anotacao, i.id AS item_id, i.titulo, i.tipo, i.capa_url "
            "FROM leitura l JOIN item i ON i.id = l.item_id WHERE i.usuario_id = ? "
            "ORDER BY COALESCE(l.fim, l.inicio) DESC, l.id DESC",
            (g.usuario["id"],),
        )
        .fetchall()
    )
    return render_template("diario.html", registros=registros)


@bp.route("/itens/<int:item_id>/leituras", methods=("POST",))
@login_obrigatorio
def registrar(item_id):
    buscar_item(item_id)
    inicio = _data(request.form.get("inicio"))
    fim_texto = request.form.get("fim", "").strip()
    fim = _data(fim_texto)
    anotacao = request.form.get("anotacao", "").strip() or None
    hoje = _data(leituras.hoje())

    erro = None
    if inicio is None:
        erro = "Informe a data de início."
    elif inicio > hoje:
        erro = "A data de início não pode estar no futuro."
    elif fim_texto and fim is None:
        erro = "A data de término é inválida."
    elif fim is not None and (fim < inicio or fim > hoje):
        erro = "O término deve ficar entre o início e hoje."
    elif anotacao and len(anotacao) > LIMITE_ANOTACAO:
        erro = f"A anotação pode ter no máximo {LIMITE_ANOTACAO} caracteres."
    if erro:
        flash(erro, "erro")
        return redirect(url_for("itens.detalhe", item_id=item_id))

    banco = get_db()
    banco.execute(
        "INSERT INTO leitura (item_id, inicio, fim, anotacao) VALUES (?, ?, ?, ?)",
        (item_id, inicio.isoformat(), fim.isoformat() if fim else None, anotacao),
    )
    banco.commit()
    flash("Leitura registrada no diário.", "ok")
    return redirect(url_for("itens.detalhe", item_id=item_id))


@bp.route("/leituras/<int:leitura_id>/excluir", methods=("POST",))
@login_obrigatorio
def excluir(leitura_id):
    if not id_valido(leitura_id):
        abort(404)
    banco = get_db()
    leitura = banco.execute(
        "SELECT l.id, l.item_id, i.usuario_id FROM leitura l JOIN item i ON i.id = l.item_id WHERE l.id = ?",
        (leitura_id,),
    ).fetchone()
    if leitura is None:
        abort(404)
    if leitura["usuario_id"] != g.usuario["id"]:
        abort(403)
    banco.execute("DELETE FROM leitura WHERE id = ?", (leitura_id,))
    banco.commit()
    flash("Registro removido do diário.", "ok")
    return redirect(url_for("itens.detalhe", item_id=leitura["item_id"]))
