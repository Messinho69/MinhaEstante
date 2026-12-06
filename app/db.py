"""Acesso ao banco SQLite: uma conexão por requisição."""

import contextlib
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


LIMITE_ID = 2**63 - 1  # maior inteiro que o SQLite guarda


def id_valido(numero):
    """False para ids que não cabem no SQLite (ex.: 99999999999999999999): viram 404, não erro 500."""
    return isinstance(numero, int) and 0 < numero <= LIMITE_ID


def close_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


# Colunas acrescentadas depois da v0.1.1: bancos antigos recebem por ALTER TABLE.
COLUNAS_NOVAS = {
    "usuario": [
        ("perfil_publico", "INTEGER NOT NULL DEFAULT 0 CHECK (perfil_publico IN (0, 1))"),
        ("token_publico", "TEXT"),
    ],
    "item": [
        ("favorito", "INTEGER NOT NULL DEFAULT 0 CHECK (favorito IN (0, 1))"),
        ("obra", "TEXT"),
        ("fase", "TEXT"),
        ("formato", "TEXT"),
        ("editora", "TEXT"),
    ],
    "lista": [
        ("publica", "INTEGER NOT NULL DEFAULT 0 CHECK (publica IN (0, 1))"),
        ("token", "TEXT"),
        ("descricao", "TEXT"),
    ],
    "item_lista": [
        ("posicao", "INTEGER NOT NULL DEFAULT 0"),
        ("nota", "TEXT"),
    ],
}


def migrar(banco):
    for tabela, colunas in COLUNAS_NOVAS.items():
        existentes = {linha["name"] for linha in banco.execute(f"PRAGMA table_info({tabela})")}
        for nome, definicao in colunas:
            if nome not in existentes:
                banco.execute(f"ALTER TABLE {tabela} ADD COLUMN {nome} {definicao}")
    banco.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_usuario_token ON usuario(token_publico) WHERE token_publico IS NOT NULL"
    )
    banco.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_lista_token ON lista(token) WHERE token IS NOT NULL")
    banco.commit()


def init_db():
    """Cria as tabelas que ainda não existem e atualiza as antigas."""
    banco = get_db()
    with current_app.open_resource("schema.sql", mode="r", encoding="utf-8") as arquivo:
        banco.executescript(arquivo.read())
    migrar(banco)


def restringir_permissoes(caminho):
    """Só o usuário que roda o servidor lê e grava o arquivo do banco (modo 600)."""
    with contextlib.suppress(OSError):
        os.chmod(caminho, 0o600)  # sistemas sem permissões Unix (Windows) ou banco em memória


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
