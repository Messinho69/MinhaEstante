"""Cadastro, login e logout (RF01)."""
import functools
import re
import sqlite3

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    make_response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from . import limite
from .db import get_db

bp = Blueprint("auth", __name__)

MENSAGEM_LIMITE = "Muitas tentativas. Aguarde alguns minutos e tente de novo."
SENHA_MAXIMA = 128  # senhas gigantes só serviriam para gastar processador no cálculo do hash

# Hash de uma senha que ninguém usa. Quando o e-mail não existe, conferimos a senha contra
# ele para a resposta demorar o mesmo tempo e não revelar quais e-mails têm conta.
HASH_FALSO = generate_password_hash("senha-que-ninguem-usa")


def _bloqueado(modelo, regra, **contexto):
    """Resposta 429 (com Retry-After, em segundos) para quem passou do limite de tentativas."""
    resposta = make_response(render_template(modelo, **contexto), 429)
    resposta.headers["Retry-After"] = str(regra[1])
    return resposta

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SENHA_MINIMA = 8


@bp.before_app_request
def carregar_usuario():
    """Deixa o usuário logado (ou None) disponível em g.usuario."""
    g.usuario = None
    usuario_id = session.get("usuario_id")
    if usuario_id is not None:
        g.usuario = get_db().execute(
            "SELECT id, nome, email FROM usuario WHERE id = ?", (usuario_id,)
        ).fetchone()


def login_obrigatorio(view):
    @functools.wraps(view)
    def envolvida(*args, **kwargs):
        if g.usuario is None:
            return redirect(url_for("auth.entrar"))
        return view(*args, **kwargs)

    return envolvida


@bp.route("/")
def inicio():
    if g.usuario is None:
        return render_template("inicio.html")  # página de apresentação para visitantes
    return redirect(url_for("itens.acervo"))


@bp.route("/cadastro", methods=("GET", "POST"))
def cadastro():
    if g.usuario is not None:
        return redirect(url_for("auth.inicio"))

    nome = email = ""
    erros = []
    if request.method == "POST":
        chave = f"cadastro:{limite.ip_do_cliente()}"
        if limite.excedeu(chave, limite.CADASTRO_POR_IP):
            return _bloqueado("cadastro.html", limite.CADASTRO_POR_IP, nome="", email="", erros=[MENSAGEM_LIMITE])
        limite.registrar(chave)

        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        if not nome:
            erros.append("Informe o nome.")
        elif len(nome) > 100:
            erros.append("O nome pode ter no máximo 100 caracteres.")
        if not EMAIL_RE.match(email) or len(email) > 120:
            erros.append("Informe um e-mail válido.")
        if len(senha) < SENHA_MINIMA:
            erros.append(f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres.")
        elif len(senha) > SENHA_MAXIMA:
            erros.append(f"A senha pode ter no máximo {SENHA_MAXIMA} caracteres.")

        if not erros:
            banco = get_db()
            try:
                banco.execute(
                    "INSERT INTO usuario (nome, email, senha_hash) VALUES (?, ?, ?)",
                    (nome, email, generate_password_hash(senha)),
                )
                banco.commit()
            except sqlite3.IntegrityError:
                erros.append("Este e-mail já está cadastrado.")
            else:
                flash("Conta criada. Entre com seu e-mail e senha.", "ok")
                return redirect(url_for("auth.entrar"))

    status = 400 if erros else 200
    return render_template("cadastro.html", nome=nome, email=email, erros=erros), status


@bp.route("/entrar", methods=("GET", "POST"))
def entrar():
    if g.usuario is not None:
        return redirect(url_for("auth.inicio"))

    email = ""
    erro = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        ip = limite.ip_do_cliente()
        chave_conta = f"login:{ip}:{email[:120]}"
        chave_ip = f"login-ip:{ip}"
        if limite.excedeu(chave_conta, limite.LOGIN_POR_CONTA) or limite.excedeu(
            chave_ip, limite.LOGIN_POR_IP
        ):
            current_app.logger.warning("Login bloqueado por excesso de tentativas (ip %s)", ip)
            return _bloqueado("entrar.html", limite.LOGIN_POR_CONTA, email=email, erro=MENSAGEM_LIMITE)

        usuario = get_db().execute(
            "SELECT id, senha_hash FROM usuario WHERE email = ?", (email,)
        ).fetchone()

        # Sempre confere um hash (o falso, se o e-mail não existe): o tempo é o mesmo nos dois casos.
        conferiu = check_password_hash(
            usuario["senha_hash"] if usuario else HASH_FALSO, senha[:SENHA_MAXIMA]
        )

        # Mesma mensagem para e-mail inexistente e senha errada (RF01).
        if usuario is None or not conferiu or len(senha) > SENHA_MAXIMA:
            erro = "E-mail ou senha incorretos."
            limite.registrar(chave_conta)
            limite.registrar(chave_ip)
            current_app.logger.info("Falha de login (ip %s)", ip)
        else:
            limite.esquecer(chave_conta)  # quem acertou a senha não fica penalizado
            session.clear()  # evita fixação de sessão
            session["usuario_id"] = usuario["id"]
            return redirect(url_for("auth.inicio"))

    return render_template("entrar.html", email=email, erro=erro), (401 if erro else 200)


@bp.route("/sair", methods=("POST",))
def sair():
    session.clear()
    return redirect(url_for("auth.entrar"))
