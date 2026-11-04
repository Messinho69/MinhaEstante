"""RF01 e RNF01: cadastro, login, logout e proteção CSRF."""
from tests.base import BaseTeste


class TestCadastro(BaseTeste):
    def test_cadastro_valido_cria_conta_e_redireciona_para_login(self):
        r = self.cadastrar()
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/entrar"))
        self.assertEqual(len(self.consulta("SELECT * FROM usuario")), 1)

    def test_senha_nao_e_salva_em_texto_puro(self):
        self.cadastrar(senha="senha1234")
        senha_hash = self.consulta("SELECT senha_hash FROM usuario")[0]["senha_hash"]
        self.assertNotIn("senha1234", senha_hash)
        self.assertGreater(len(senha_hash), 30)

    def test_senha_curta_e_recusada(self):
        r = self.cadastrar(senha="1234567")
        self.assertEqual(r.status_code, 400)
        self.assertIn("pelo menos 8 caracteres", r.get_data(as_text=True))
        self.assertEqual(self.consulta("SELECT * FROM usuario"), [])

    def test_senha_com_oito_caracteres_e_aceita(self):
        self.assertEqual(self.cadastrar(senha="12345678").status_code, 302)

    def test_email_invalido_e_recusado(self):
        r = self.cadastrar(email="isso-nao-e-email")
        self.assertEqual(r.status_code, 400)
        self.assertIn("e-mail válido", r.get_data(as_text=True))

    def test_nome_vazio_e_recusado(self):
        r = self.cadastrar(nome="   ")
        self.assertEqual(r.status_code, 400)

    def test_email_repetido_e_recusado_sem_diferenciar_maiusculas(self):
        self.cadastrar(email="ana@exemplo.com")
        r = self.cadastrar(nome="Outra", email="ANA@Exemplo.com")
        self.assertEqual(r.status_code, 400)
        self.assertIn("já está cadastrado", r.get_data(as_text=True))
        self.assertEqual(len(self.consulta("SELECT * FROM usuario")), 1)


class TestLogin(BaseTeste):
    def setUp(self):
        super().setUp()
        self.cadastrar()

    def test_login_correto_abre_a_area_do_usuario(self):
        r = self.entrar()
        self.assertEqual(r.status_code, 302)
        pagina = self.client.get("/", follow_redirects=True)
        self.assertEqual(pagina.status_code, 200)
        texto = pagina.get_data(as_text=True)
        self.assertIn("Meu acervo", texto)
        self.assertIn("Ana", texto)

    def test_senha_errada_mostra_erro_generico(self):
        r = self.entrar(senha="errada1234")
        self.assertEqual(r.status_code, 401)
        self.assertIn("E-mail ou senha incorretos.", r.get_data(as_text=True))

    def test_email_inexistente_mostra_a_mesma_mensagem(self):
        r = self.entrar(email="ninguem@exemplo.com")
        self.assertEqual(r.status_code, 401)
        self.assertIn("E-mail ou senha incorretos.", r.get_data(as_text=True))

    def test_visitante_ve_a_pagina_de_apresentacao(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Começar gratuitamente", r.get_data(as_text=True))

    def test_pagina_restrita_sem_login_redireciona_para_entrar(self):
        r = self.client.get("/acervo")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/entrar"))

    def test_logout_encerra_a_sessao(self):
        self.entrar()
        self.post("/sair")
        r = self.client.get("/acervo")
        self.assertEqual(r.status_code, 302)


class TestSeguranca(BaseTeste):
    def test_post_sem_token_csrf_e_recusado(self):
        r = self.client.post("/cadastro", data={"nome": "A", "email": "a@b.co", "senha": "12345678"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.consulta("SELECT * FROM usuario"), [])

    def test_post_com_token_errado_e_recusado(self):
        with self.client.session_transaction() as s:
            s["_csrf"] = "certo"
        r = self.client.post(
            "/cadastro", data={"_csrf": "errado", "nome": "A", "email": "a@b.co", "senha": "12345678"}
        )
        self.assertEqual(r.status_code, 400)

    def test_cabecalhos_de_seguranca_presentes(self):
        r = self.client.get("/entrar")
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(r.headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])
