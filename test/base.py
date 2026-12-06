"""Base comum dos testes: aplicação com banco temporário e atalhos de uso."""

import os
import tempfile
import unittest

from app import create_app

TOKEN = "token-de-teste"


class BaseTeste(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "chave-de-teste",
                "SESSION_COOKIE_SECURE": False,  # o cliente de teste fala http
                "DATABASE": os.path.join(self.pasta.name, "teste.db"),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.pasta.cleanup()

    # --- atalhos -----------------------------------------------------------
    def post(self, url, dados=None, client=None, **opcoes):
        """POST com token CSRF válido já incluído."""
        client = client or self.client
        with client.session_transaction() as sessao:
            sessao["_csrf"] = TOKEN
        corpo = dict(dados or {})
        corpo["_csrf"] = TOKEN
        return client.post(url, data=corpo, **opcoes)

    def cadastrar(self, nome="Ana", email="ana@exemplo.com", senha="senha1234", client=None):
        return self.post("/cadastro", {"nome": nome, "email": email, "senha": senha}, client)

    def entrar(self, email="ana@exemplo.com", senha="senha1234", client=None):
        return self.post("/entrar", {"email": email, "senha": senha}, client)

    def novo_cliente_logado(self, nome="Ana", email="ana@exemplo.com", senha="senha1234"):
        """Cria um usuário e devolve um cliente HTTP já autenticado."""
        cliente = self.app.test_client()
        self.cadastrar(nome, email, senha, cliente)
        self.entrar(email, senha, cliente)
        return cliente

    def logar(self):
        """Deixa self.client autenticado como Ana."""
        self.cadastrar()
        self.entrar()

    def criar_item(self, client=None, **campos):
        """Cadastra um item e devolve o id. Padrão: livro 'Duna' sem total."""
        dados = {"titulo": "Duna", "tipo": "livro"}
        dados.update(campos)
        resposta = self.post("/itens/novo", dados, client)
        assert resposta.status_code == 302, resposta.get_data(as_text=True)
        return int(resposta.headers["Location"].rsplit("/", 1)[1])

    def consulta(self, sql, parametros=()):
        with self.app.app_context():
            from app.db import get_db

            return get_db().execute(sql, parametros).fetchall()
