"""Checklist de segurança: limite de tentativas (item 17)."""
import time
from unittest import mock

from tests.base import BaseTeste

OUTRO_IP = {"REMOTE_ADDR": "203.0.113.7"}


class TestLimiteDeLogin(BaseTeste):
    def setUp(self):
        super().setUp()
        self.cadastrar()

    def errar(self, n, email="ana@exemplo.com", **opcoes):
        return [
            self.post("/entrar", {"email": email, "senha": "errada-123"}, **opcoes) for _ in range(n)
        ]

    def test_cinco_erros_ainda_respondem_senha_incorreta(self):
        for resposta in self.errar(5):
            self.assertEqual(resposta.status_code, 401)

    def test_sexta_tentativa_e_bloqueada_mesmo_com_a_senha_certa(self):
        self.errar(5)
        resposta = self.entrar()  # senha correta
        self.assertEqual(resposta.status_code, 429)
        self.assertEqual(resposta.headers["Retry-After"], "900")
        self.assertIn("Muitas tentativas", resposta.get_data(as_text=True))
        with self.client.session_transaction() as sessao:
            self.assertNotIn("usuario_id", sessao)

    def test_bloqueio_vale_so_para_aquela_conta_e_aquele_ip(self):
        self.errar(5)
        self.cadastrar("Bia", "bia@exemplo.com", "outrasenha1")
        # outra conta, mesmo IP: segue liberada
        resposta = self.entrar("bia@exemplo.com", "outrasenha1", client=self.app.test_client())
        self.assertEqual(resposta.status_code, 302)
        # mesma conta, outro IP: segue liberada
        resposta = self.post(
            "/entrar",
            {"email": "ana@exemplo.com", "senha": "senha1234"},
            client=self.app.test_client(),
            environ_base=OUTRO_IP,
        )
        self.assertEqual(resposta.status_code, 302)

    def test_acerto_zera_a_contagem_da_conta(self):
        self.errar(4)
        self.assertEqual(self.entrar().status_code, 302)
        # novo navegador (sem sessão): os 4 erros anteriores não contam mais
        for resposta in self.errar(4, client=self.app.test_client()):
            self.assertEqual(resposta.status_code, 401)

    def test_depois_da_janela_volta_a_liberar(self):
        self.errar(5)
        self.assertEqual(self.entrar().status_code, 429)
        with mock.patch("app.limite.agora", return_value=time.time() + 16 * 60):
            self.assertEqual(self.entrar().status_code, 302)

    def test_um_ip_testando_muitas_contas_tambem_e_barrado(self):
        # 30 e-mails diferentes, nenhum passa de 1 erro: só o limite por IP pega.
        for i in range(30):
            self.post("/entrar", {"email": f"alvo{i}@exemplo.com", "senha": "x" * 9})
        resposta = self.post("/entrar", {"email": "alvo99@exemplo.com", "senha": "x" * 9})
        self.assertEqual(resposta.status_code, 429)

    def test_email_gigante_nao_estoura_a_chave(self):
        resposta = self.post("/entrar", {"email": "a" * 5000 + "@b.co", "senha": "x" * 9})
        self.assertEqual(resposta.status_code, 401)
        chaves = [linha["chave"] for linha in self.consulta("SELECT chave FROM tentativa")]
        self.assertTrue(all(len(chave) < 200 for chave in chaves))

    def test_linhas_antigas_sao_apagadas(self):
        self.errar(1)
        with mock.patch("app.limite.agora", return_value=time.time() + 2 * 24 * 3600):
            self.errar(1)
        self.assertEqual(self.consulta("SELECT COUNT(*) FROM tentativa")[0][0], 2)  # só as novas


class TestLimiteDeCadastro(BaseTeste):
    def test_onze_cadastros_seguidos_do_mesmo_ip(self):
        for i in range(10):
            resposta = self.cadastrar(email=f"u{i}@exemplo.com")
            self.assertEqual(resposta.status_code, 302)
        resposta = self.cadastrar(email="u11@exemplo.com")
        self.assertEqual(resposta.status_code, 429)
        self.assertEqual(self.consulta("SELECT COUNT(*) FROM usuario")[0][0], 10)

    def test_outro_ip_nao_e_afetado(self):
        for i in range(10):
            self.cadastrar(email=f"u{i}@exemplo.com")
        resposta = self.post(
            "/cadastro",
            {"nome": "Zé", "email": "ze@exemplo.com", "senha": "senha1234"},
            environ_base=OUTRO_IP,
        )
        self.assertEqual(resposta.status_code, 302)


class CatalogoVazio:
    def buscar(self, titulo, limite=10):
        return []


class TestLimiteDaBuscaNoCatalogo(BaseTeste):
    def setUp(self):
        super().setUp()
        self.app.config["CATALOGO"] = CatalogoVazio()
        self.logar()

    def test_trinta_buscas_por_minuto_no_maximo(self):
        for _ in range(30):
            self.assertEqual(self.client.get("/catalogo/buscar?q=duna").status_code, 200)
        resposta = self.client.get("/catalogo/buscar?q=duna")
        self.assertEqual(resposta.status_code, 429)
        self.assertEqual(resposta.headers["Retry-After"], "60")
        self.assertIn("erro", resposta.get_json())

    def test_o_limite_e_por_usuario(self):
        for _ in range(30):
            self.client.get("/catalogo/buscar?q=duna")
        outro = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.assertEqual(outro.get("/catalogo/buscar?q=duna").status_code, 200)
