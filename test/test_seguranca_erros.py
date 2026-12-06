"""Checklist de segurança: erros sem detalhe e validação no servidor (itens 12 e 13)."""

from tests.base import BaseTeste

PISTAS_DE_VAZAMENTO = ("Traceback", "werkzeug", "Werkzeug", "sqlite3", "/home/", 'File "')


class TestErrosSemDetalhe(BaseTeste):
    def confere_generica(self, resposta, codigo):
        self.assertEqual(resposta.status_code, codigo)
        texto = resposta.get_data(as_text=True)
        for pista in PISTAS_DE_VAZAMENTO:
            self.assertNotIn(pista, texto)
        self.assertIn(str(codigo), texto)

    def test_pagina_inexistente(self):
        self.confere_generica(self.client.get("/nao-existe"), 404)

    def test_metodo_nao_permitido(self):
        self.confere_generica(self.client.get("/sair"), 405)

    def test_sem_token_csrf(self):
        self.confere_generica(self.client.post("/entrar", data={"email": "a@b.co"}), 400)

    def test_corpo_grande_demais(self):
        self.logar()
        resposta = self.post("/itens/novo", {"titulo": "x", "tipo": "livro", "sinopse": "a" * 400_000})
        self.confere_generica(resposta, 413)

    def test_erro_interno_nao_mostra_o_motivo(self):
        @self.app.route("/_explode")
        def explode():
            raise RuntimeError("segredo-interno em /home/aluno/hqs.db")

        with self.assertLogs(self.app.logger, level="ERROR") as registro:
            resposta = self.client.get("/_explode")

        self.confere_generica(resposta, 500)
        self.assertNotIn("segredo-interno", resposta.get_data(as_text=True))
        # ...mas o detalhe fica no log do servidor, para quem administra.
        self.assertIn("segredo-interno", "\n".join(registro.output))


class TestValidacaoNoServidor(BaseTeste):
    """O navegador valida, mas quem ataca não usa o navegador."""

    def setUp(self):
        super().setUp()
        self.logar()

    def novo(self, **campos):
        dados = {"titulo": "Duna", "tipo": "livro"}
        dados.update(campos)
        return self.post("/itens/novo", dados)

    def test_tipo_fora_da_lista(self):
        self.assertEqual(self.novo(tipo="filme").status_code, 400)

    def test_titulo_enorme(self):
        self.assertEqual(self.novo(titulo="x" * 201).status_code, 400)

    def test_capa_com_esquema_perigoso(self):
        for url in ("javascript:alert(1)", "http://exemplo.com/a.png", "data:text/html,<script>"):
            self.assertEqual(self.novo(capa_url=url).status_code, 400, url)

    def test_numeros_absurdos_ou_nao_numericos(self):
        for total in ("-5", "0", "abc", "1e9", "9" * 5000):
            self.assertEqual(self.novo(total=total).status_code, 400, total)

    def test_nota_e_progresso_fora_do_limite(self):
        item = self.criar_item(total="100")
        for nota in ("0", "6", "-1", "x"):
            resposta = self.post(f"/itens/{item}/avaliacao", {"nota": nota})
            self.assertEqual(resposta.status_code, 302)
        self.assertIsNone(self.consulta("SELECT nota FROM item WHERE id = ?", (item,))[0]["nota"])
        self.post(f"/itens/{item}/progresso", {"progresso": "101"})
        self.assertEqual(self.consulta("SELECT progresso FROM item WHERE id = ?", (item,))[0][0], 0)

    def test_status_inventado(self):
        item = self.criar_item()
        self.assertEqual(self.post(f"/itens/{item}/status", {"status": "arquivado"}).status_code, 400)
