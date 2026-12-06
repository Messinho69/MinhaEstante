"""Checklist de segurança: login de verdade (item 4)."""

from unittest import mock

from app import auth
from tests.base import BaseTeste


class TestSenhasEEnumeracao(BaseTeste):
    def setUp(self):
        super().setUp()
        self.cadastrar()

    def test_senha_nunca_fica_em_texto_puro(self):
        senha_hash = self.consulta("SELECT senha_hash FROM usuario")[0][0]
        self.assertNotIn("senha1234", senha_hash)
        self.assertTrue(senha_hash.startswith(("scrypt:", "pbkdf2:")))

    def test_mesma_senha_gera_hashes_diferentes(self):
        self.cadastrar("Bia", "bia@exemplo.com", "senha1234")
        hashes = {linha[0] for linha in self.consulta("SELECT senha_hash FROM usuario")}
        self.assertEqual(len(hashes), 2)

    def test_mesma_mensagem_para_email_inexistente_e_senha_errada(self):
        errada = self.post("/entrar", {"email": "ana@exemplo.com", "senha": "errada-123"})
        inexistente = self.post("/entrar", {"email": "ninguem@exemplo.com", "senha": "errada-123"})
        self.assertEqual(errada.status_code, inexistente.status_code)
        self.assertIn("E-mail ou senha incorretos", errada.get_data(as_text=True))
        self.assertIn("E-mail ou senha incorretos", inexistente.get_data(as_text=True))

    def test_email_inexistente_tambem_gasta_o_calculo_do_hash(self):
        """Sem isso, a resposta mais rápida revelaria quais e-mails não têm conta."""
        with mock.patch("app.auth.check_password_hash", wraps=auth.check_password_hash) as conferir:
            self.post("/entrar", {"email": "ninguem@exemplo.com", "senha": "qualquer-123"})
        conferir.assert_called_once()
        self.assertEqual(conferir.call_args.args[0], auth.HASH_FALSO)

    def test_senha_gigante_e_recusada_no_cadastro_e_nem_chega_ao_hash_no_login(self):
        resposta = self.cadastrar("Bia", "bia@exemplo.com", "x" * 129)
        self.assertEqual(resposta.status_code, 400)
        with mock.patch("app.auth.check_password_hash", wraps=auth.check_password_hash) as conferir:
            resposta = self.post("/entrar", {"email": "ana@exemplo.com", "senha": "x" * 100_000})
        self.assertEqual(resposta.status_code, 401)
        self.assertLessEqual(len(conferir.call_args.args[1]), auth.SENHA_MAXIMA)

    def test_login_troca_a_sessao_e_logout_a_destroi(self):
        with self.client.session_transaction() as sessao:
            sessao["marca-antiga"] = "x"
        self.entrar()
        with self.client.session_transaction() as sessao:
            self.assertNotIn("marca-antiga", sessao)  # sessão recriada: sem fixação
            self.assertIn("usuario_id", sessao)
        self.post("/sair")
        with self.client.session_transaction() as sessao:
            self.assertNotIn("usuario_id", sessao)
        self.assertEqual(self.client.get("/acervo").status_code, 302)  # voltou para o login

    def test_cookie_de_sessao_nao_e_legivel_por_script(self):
        resposta = self.entrar()
        cookie = resposta.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
