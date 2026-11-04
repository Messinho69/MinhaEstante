"""Acesso ao banco SQLite: uma conexão por requisição."""
import os
import sqlite3

from flask import current_app, g


def get_db():
    if "db" not in g:
        conexao = sqlite3.connect(current_app.config["DATABASE"])
        conexao.row_factory = sqlite3.Row
        conexao.execute("PRAGMA foreign_keys = ON")
        # lower() do SQLite só trata ASCII; esta função ignora maiúsculas com acentos.
        conexao.create_function("minusculas", 1, lambda s: s.casefold() if s else s)
        g.db = conexao
    return g.db


def close_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


def init_db():
    """Cria as tabelas que ainda não existem."""
    with current_app.open_resource("schema.sql") as arquivo:
        get_db().executescript(arquivo.read().decode("utf-8"))


def restringir_permissoes(caminho):
    """Só o usuário que roda o servidor lê e grava o arquivo do banco (modo 600)."""
    try:
        os.chmod(caminho, 0o600)
    except OSError:
        pass  # sistemas sem permissões Unix (Windows) ou banco em memória


def init_app(app):
    pasta = os.path.dirname(app.config["DATABASE"])
    if pasta and not os.path.isdir(pasta):
        os.makedirs(pasta, mode=0o700, exist_ok=True)  # pasta criada por nós: só o dono entra
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_comando():
        """Cria as tabelas do banco."""
        init_db()
        print("Banco inicializado.")

    with app.app_context():
        init_db()
    restringir_permissoes(app.config["DATABASE"])
