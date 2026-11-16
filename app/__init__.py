"""Fábrica da aplicação Flask (camada de configuração do MVC)."""
import hmac
import secrets

from flask import Flask, abort, render_template, request, session
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

CHAVE_DE_DESENVOLVIMENTO = "chave-apenas-para-desenvolvimento"
TAMANHO_MINIMO_DA_CHAVE = 16


def _garantir_chave_secreta(app):
    """Recusa subir em produção sem uma SECRET_KEY própria e forte.

    Quem conhece a chave consegue forjar o cookie de sessão e entrar como qualquer usuário.
    """
    desenvolvimento = app.config.get("TESTING") or app.config.get("APP_ENV") == "development"
    chave = app.config.get("SECRET_KEY")

    if desenvolvimento:
        app.config["SECRET_KEY"] = chave or CHAVE_DE_DESENVOLVIMENTO
        return
    if not chave:
        raise RuntimeError(
            "Defina a variável de ambiente SECRET_KEY antes de subir o sistema. "
            'Para gerar uma: python -c "import secrets; print(secrets.token_hex(32))"'
        )
    if chave == CHAVE_DE_DESENVOLVIMENTO or len(chave) < TAMANHO_MINIMO_DA_CHAVE:
        raise RuntimeError(
            f"SECRET_KEY fraca: use pelo menos {TAMANHO_MINIMO_DA_CHAVE} caracteres aleatórios."
        )


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    if config:
        app.config.update(config)

    _garantir_chave_secreta(app)

    saltos = app.config["PROXY_HOPS"]
    if saltos > 0:
        # Atrás de um proxy, request.remote_addr e request.is_secure vêm dos cabeçalhos
        # X-Forwarded-*. Só confie neles se houver mesmo um proxy seu à frente.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=saltos, x_proto=saltos, x_host=saltos)

    from . import db

    db.init_app(app)

    @app.get("/health")
    def health_check():
        """Endpoint usado pela hospedagem para verificar app e conexão com SQLite."""
        db.get_db().execute("SELECT 1").fetchone()
        return {"status": "ok"}, 200

    # --- Proteção contra CSRF (RNF01) -------------------------------------
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def proteger_csrf():
        if request.method == "POST":
            esperado = session.get("_csrf", "")
            enviado = request.form.get("_csrf", "")
            if not esperado or not hmac.compare_digest(esperado, enviado):
                abort(400)

    # --- Cabeçalhos de segurança (RNF01) ----------------------------------
    @app.after_request
    def cabecalhos_de_seguranca(resposta):
        cabecalhos = resposta.headers
        cabecalhos["X-Content-Type-Options"] = "nosniff"
        cabecalhos["X-Frame-Options"] = "DENY"
        cabecalhos["Referrer-Policy"] = "same-origin"
        cabecalhos["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' https: data:; "
            "script-src 'self'; style-src 'self'; form-action 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; object-src 'none'"
        )
        cabecalhos["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        )
        cabecalhos["Cross-Origin-Opener-Policy"] = "same-origin"
        cabecalhos["Cross-Origin-Resource-Policy"] = "same-origin"
        if request.endpoint != "static":
            # Páginas com dados da conta não podem ficar guardadas no cache do navegador
            # (o botão "voltar" mostraria o acervo de quem já saiu).
            cabecalhos["Cache-Control"] = "no-store"
        if request.is_secure and app.config["SESSION_COOKIE_SECURE"]:
            cabecalhos["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        # Sem Access-Control-Allow-Origin de propósito: nenhum outro site pode ler as respostas.
        return resposta

    # --- Páginas de erro --------------------------------------------------
    # Mensagens fixas: nada de rastreio de pilha, caminho de arquivo ou texto de exceção.
    mensagens = {
        400: "Requisição inválida. Volte e tente de novo.",
        403: "Acesso negado a este conteúdo.",
        404: "Página não encontrada.",
        405: "Esta ação não é permitida aqui.",
        413: "Os dados enviados são grandes demais.",
        429: "Muitas tentativas. Aguarde um pouco e tente de novo.",
        500: "Algo deu errado do nosso lado. Tente novamente em instantes.",
    }
    mensagem_padrao = "Não foi possível concluir a requisição."

    @app.errorhandler(HTTPException)
    def pagina_de_erro(erro):
        codigo = erro.code or 500
        return (
            render_template("erro.html", codigo=codigo, mensagem=mensagens.get(codigo, mensagem_padrao)),
            codigo,
        )

    @app.errorhandler(Exception)
    def erro_inesperado(erro):
        # O detalhe vai só para o log do servidor; quem usa o sistema vê a mensagem genérica.
        app.logger.exception("Erro inesperado em %s %s", request.method, request.path)
        return render_template("erro.html", codigo=500, mensagem=mensagens[500]), 500

    # --- Blueprints (controllers) ----------------------------------------
    from . import auth, catalogo, diario, itens, listas, perfil, publico

    app.register_blueprint(auth.bp)
    app.register_blueprint(itens.bp)
    app.register_blueprint(listas.bp)
    app.register_blueprint(catalogo.bp)
    app.register_blueprint(diario.bp)
    app.register_blueprint(perfil.bp)
    app.register_blueprint(publico.bp)

    return app
