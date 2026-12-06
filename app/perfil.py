"""Perfil com estatísticas e a opção de torná-lo público (inspirado no Gibizin)."""

import secrets

from flask import Blueprint, flash, g, redirect, render_template, url_for

from . import estatisticas
from .auth import login_obrigatorio
from .db import get_db

bp = Blueprint("perfil", __name__)


def novo_token():
    return secrets.token_urlsafe(9)  # difícil de adivinhar; vale também para listas


@bp.route("/perfil")
@login_obrigatorio
def index():
    banco = get_db()
    dados = banco.execute(
        "SELECT perfil_publico, token_publico FROM usuario WHERE id = ?", (g.usuario["id"],)
    ).fetchone()
    return render_template(
        "perfil.html",
        est=estatisticas.calcular(banco, g.usuario["id"]),
        publico=bool(dados["perfil_publico"]),
        token=dados["token_publico"],
    )


@bp.route("/perfil/publico", methods=("POST",))
@login_obrigatorio
def alternar_publico():
    banco = get_db()
    dados = banco.execute(
        "SELECT perfil_publico, token_publico FROM usuario WHERE id = ?", (g.usuario["id"],)
    ).fetchone()
    tornar_publico = not dados["perfil_publico"]
    token = dados["token_publico"] or novo_token()
    banco.execute(
        "UPDATE usuario SET perfil_publico = ?, token_publico = ? WHERE id = ?",
        (1 if tornar_publico else 0, token, g.usuario["id"]),
    )
    banco.commit()
    flash("Seu perfil agora é público." if tornar_publico else "Seu perfil voltou a ser privado.", "ok")
    return redirect(url_for("perfil.index"))
