"""RF02 e RF03: cadastro, edição e exclusão de itens; status; isolamento entre usuários."""

from tests.base import BaseTeste


class TestCadastroDeItens(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()

    def test_item_valido_e_salvo_com_status_inicial_quero_ler(self):
        item_id = self.criar_item(titulo="Watchmen", tipo="HQ", autor="Alan Moore", total="12")
        linha = self.consulta("SELECT * FROM item WHERE id = ?", (item_id,))[0]
        self.assertEqual(linha["titulo"], "Watchmen")
        self.assertEqual(linha["tipo"], "HQ")
        self.assertEqual(linha["status"], "quero ler")
        self.assertEqual(linha["total"], 12)
        self.assertEqual(linha["progresso"], 0)

    def test_item_salvo_aparece_na_listagem(self):
        self.criar_item(titulo="Sandman")
        pagina = self.client.get("/acervo").get_data(as_text=True)
        self.assertIn("Sandman", pagina)

    def test_titulo_obrigatorio(self):
        r = self.post("/itens/novo", {"titulo": "  ", "tipo": "livro"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Informe o título", r.get_data(as_text=True))
        self.assertEqual(self.consulta("SELECT * FROM item"), [])

    def test_tipo_obrigatorio_e_restrito(self):
        r = self.post("/itens/novo", {"titulo": "X", "tipo": "filme"})
        self.assertEqual(r.status_code, 400)
        r = self.post("/itens/novo", {"titulo": "X"})
        self.assertEqual(r.status_code, 400)

    def test_total_deve_ser_inteiro_positivo(self):
        for ruim in ("0", "-3", "abc", "2.5"):
            r = self.post("/itens/novo", {"titulo": "X", "tipo": "livro", "total": ruim})
            self.assertEqual(r.status_code, 400, ruim)

    def test_capa_precisa_ser_https(self):
        r = self.post("/itens/novo", {"titulo": "X", "tipo": "livro", "capa_url": "javascript:alert(1)"})
        self.assertEqual(r.status_code, 400)
        r = self.post("/itens/novo", {"titulo": "X", "tipo": "livro", "capa_url": "http://x.com/a.jpg"})
        self.assertEqual(r.status_code, 400)
        r = self.post("/itens/novo", {"titulo": "X", "tipo": "livro", "capa_url": "https://x.com/a.jpg"})
        self.assertEqual(r.status_code, 302)

    def test_titulo_com_html_e_escapado_na_pagina(self):
        item_id = self.criar_item(titulo="<script>alert(1)</script>")
        for url in ("/acervo", f"/itens/{item_id}"):
            texto = self.client.get(url).get_data(as_text=True)
            self.assertNotIn("<script>alert(1)</script>", texto)
            self.assertIn("&lt;script&gt;", texto)

    def test_acervo_vazio_mostra_mensagem(self):
        self.assertIn("acervo está vazio", self.client.get("/acervo").get_data(as_text=True))


class TestEdicaoEExclusao(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.item_id = self.criar_item(titulo="Antigo", tipo="livro", total="100")

    def test_editar_atualiza_os_dados(self):
        r = self.post(
            f"/itens/{self.item_id}/editar",
            {"titulo": "Novo título", "tipo": "HQ", "autor": "Fulano", "total": "50"},
        )
        self.assertEqual(r.status_code, 302)
        linha = self.consulta("SELECT * FROM item WHERE id = ?", (self.item_id,))[0]
        self.assertEqual(
            (linha["titulo"], linha["tipo"], linha["autor"], linha["total"]), ("Novo título", "HQ", "Fulano", 50)
        )

    def test_editar_com_dado_invalido_nao_altera(self):
        self.post(f"/itens/{self.item_id}/editar", {"titulo": "", "tipo": "livro"})
        linha = self.consulta("SELECT titulo FROM item WHERE id = ?", (self.item_id,))[0]
        self.assertEqual(linha["titulo"], "Antigo")

    def test_excluir_pede_confirmacao_antes_de_remover(self):
        r = self.client.get(f"/itens/{self.item_id}/excluir")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Tem certeza", r.get_data(as_text=True))
        self.assertEqual(len(self.consulta("SELECT * FROM item")), 1)

    def test_excluir_remove_o_item(self):
        r = self.post(f"/itens/{self.item_id}/excluir")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.consulta("SELECT * FROM item"), [])


class TestStatus(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.item_id = self.criar_item(titulo="Saga", total="20")

    def status_do_item(self):
        return self.consulta("SELECT status FROM item WHERE id = ?", (self.item_id,))[0]["status"]

    def test_alterar_status_e_refletido(self):
        for novo in ("lendo", "lido", "quero ler"):
            self.post(f"/itens/{self.item_id}/status", {"status": novo})
            self.assertEqual(self.status_do_item(), novo)

    def test_status_invalido_e_recusado(self):
        r = self.post(f"/itens/{self.item_id}/status", {"status": "abandonado"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.status_do_item(), "quero ler")

    def test_marcar_como_lido_completa_o_progresso(self):
        self.post(f"/itens/{self.item_id}/status", {"status": "lido"})
        linha = self.consulta("SELECT progresso, total FROM item WHERE id = ?", (self.item_id,))[0]
        self.assertEqual(linha["progresso"], linha["total"])


class TestIsolamentoEntreUsuarios(BaseTeste):
    def setUp(self):
        super().setUp()
        self.ana = self.novo_cliente_logado("Ana", "ana@exemplo.com")
        self.bia = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.item_da_ana = self.criar_item(client=self.ana, titulo="Segredo da Ana")

    def test_outro_usuario_recebe_acesso_negado_ao_abrir_item(self):
        self.assertEqual(self.bia.get(f"/itens/{self.item_da_ana}").status_code, 403)

    def test_outro_usuario_nao_consegue_alterar_nem_excluir(self):
        self.assertEqual(self.post(f"/itens/{self.item_da_ana}/status", {"status": "lido"}, self.bia).status_code, 403)
        self.assertEqual(
            self.post(f"/itens/{self.item_da_ana}/editar", {"titulo": "X", "tipo": "HQ"}, self.bia).status_code, 403
        )
        self.assertEqual(self.post(f"/itens/{self.item_da_ana}/excluir", None, self.bia).status_code, 403)
        linha = self.consulta("SELECT titulo, status FROM item WHERE id = ?", (self.item_da_ana,))[0]
        self.assertEqual((linha["titulo"], linha["status"]), ("Segredo da Ana", "quero ler"))

    def test_acervo_mostra_apenas_itens_do_proprio_usuario(self):
        self.assertNotIn("Segredo da Ana", self.bia.get("/acervo").get_data(as_text=True))
        self.assertIn("Segredo da Ana", self.ana.get("/acervo").get_data(as_text=True))

    def test_item_inexistente_retorna_404(self):
        self.assertEqual(self.ana.get("/itens/99999").status_code, 404)

    def test_paginas_de_itens_exigem_login(self):
        anonimo = self.app.test_client()
        for url in ("/acervo", "/itens/novo", f"/itens/{self.item_da_ana}"):
            r = anonimo.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertTrue(r.headers["Location"].endswith("/entrar"), url)
