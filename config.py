"""Configuração da aplicação. Valores sensíveis vêm de variáveis de ambiente."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # "development" só é usado por `python run.py` na máquina local. Qualquer outro valor
    # (inclusive vazio) é tratado como produção e liga as proteções mais rígidas.
    APP_ENV = os.environ.get("APP_ENV", "production")

    # Sem valor padrão de propósito: com uma chave conhecida, qualquer pessoa forjaria o
    # cookie de sessão e entraria como outro usuário. A fábrica recusa subir sem ela.
    SECRET_KEY = os.environ.get("SECRET_KEY")

    DATABASE = os.environ.get("DATABASE", os.path.join(BASE_DIR, "instance", "hqs.db"))

    GOOGLE_BOOKS_URL = "https://www.googleapis.com/books/v1/volumes"
    CATALOGO_TIMEOUT = 5  # segundos
    GOOGLE_BOOKS_API_KEY = os.environ.get("GOOGLE_BOOKS_API_KEY")  # opcional

    DEBUG = False  # o depurador do Werkzeug executa código no servidor: nunca em produção
    MAX_CONTENT_LENGTH = 256 * 1024  # bytes; os formulários reais têm poucos KB

    # Quantos proxies (Nginx, balanceador da hospedagem) ficam à frente do app. Com 0, o IP
    # e o esquema (http/https) são os da conexão direta; ajuste ao publicar atrás de proxy.
    PROXY_HOPS = int(os.environ.get("PROXY_HOPS", "0"))

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # O cookie só trafega por HTTPS, exceto no desenvolvimento local (http://127.0.0.1).
    SESSION_COOKIE_SECURE = (
        os.environ.get("SESSION_COOKIE_SECURE", "0" if APP_ENV == "development" else "1") == "1"
    )
