"""Guias de leitura (lista ordenada, descrição, nota por item) e descoberta no acervo."""

import sqlite3

from tests.base import BaseTeste


class GuiasTeste(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.a = self.criar_item(titulo="Ano Um", tipo="HQ")
        self.b = self.criar_item(titulo="Longo Dia das Bruxas", tipo="HQ")
        self.c = self.criar_item(titulo="Asilo Arkham", tipo="HQ")
        self.post("/listas/nova", {"nome": "Guia Batman"})
        for i in (self.c, self.a, self.b):  # ordem de inclusão = ordem do guia
            self.post("/listas/itens/adicionar", {"lista_id": 1, "item_id": i})

    def ordem(self, corpo):
        nomes = ("Asilo Arkham", "Ano Um", "Longo Dia das Bruxas")
        return None, sorted(nomes, key=corpo.index)

    def consulta(self, sql, *args):
        banco = sqlite3.connect(self.app.config["DATABASE"])
        try:
            return banco.execute(sql, args).fetchone()[0]
        finally:
            banco.close()

    def test_itens_seguem_a_ordem_de_inclusao(self):
        corpo = self.client.get("/listas?id=1").get_data(as_text=True)
        self.assertEqual(self.ordem(corpo)[1], ["Asilo Arkham", "Ano Um", "Longo Dia das Bruxas"])

    def test_mover_para_baixo_e_para_cima(self):
        self.post(f"/listas/1/itens/{self.c}/mover", {"direcao": "baixo"})
        corpo = self.client.get("/listas?id=1").get_data(as_text=True)
        self.assertEqual(self.ordem(corpo)[1], ["Ano Um", "Asilo Arkham", "Longo Dia das Bruxas"])
        self.post(f"/listas/1/itens/{self.c}/mover", {"direcao": "cima"})
        corpo = self.client.get("/listas?id=1").get_data(as_text=True)
        self.assertEqual(self.ordem(corpo)[1], ["Asilo Arkham", "Ano Um", "Longo Dia das Bruxas"])

    def test_mover_no_limite_nao_quebra(self):
        self.assertEqual(self.post(f"/listas/1/itens/{self.c}/mover", {"direcao": "cima"}).status_code, 302)

    def test_direcao_invalida_da_400(self):
        self.assertEqual(self.post(f"/listas/1/itens/{self.c}/mover", {"direcao": "x"}).status_code, 400)

    def test_item_fora_da_lista_da_404(self):
        outro = self.criar_item(titulo="Solto")
        self.assertEqual(self.post(f"/listas/1/itens/{outro}/mover", {"direcao": "baixo"}).status_code, 404)

    def test_descricao_e_nota_aparecem_na_pagina_publica(self):
        self.post("/listas/1/descricao", {"descricao": "Comece por aqui"})
        self.post(f"/listas/1/itens/{self.a}/nota", {"nota": "Leia antes de Crise"})
        self.post("/listas/1/publica")
        token = self.consulta("SELECT token FROM lista")
        corpo = self.app.test_client().get(f"/l/{token}").get_data(as_text=True)
        self.assertIn("Comece por aqui", corpo)
        self.assertIn("Leia antes de Crise", corpo)
        self.assertEqual(sorted(("Asilo Arkham", "Ano Um", "Longo Dia das Bruxas"), key=corpo.index)[0], "Asilo Arkham")

    def test_limites_de_descricao_e_nota(self):
        self.post("/listas/1/descricao", {"descricao": "x" * 1001})
        self.post(f"/listas/1/itens/{self.a}/nota", {"nota": "y" * 301})
        self.assertIsNone(self.consulta("SELECT descricao FROM lista"))
        self.assertIsNone(self.consulta("SELECT nota FROM item_lista WHERE item_id = ?", self.a))

    def test_html_na_descricao_e_escapado(self):
        self.post("/listas/1/descricao", {"descricao": "<script>alert(1)</script>"})
        corpo = self.client.get("/listas?id=1").get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", corpo)

    def test_estranho_nao_edita_guia_de_outro_usuario(self):
        outro = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.assertEqual(self.post("/listas/1/descricao", {"descricao": "x"}, outro).status_code, 403)
        self.assertEqual(self.post(f"/listas/1/itens/{self.a}/nota", {"nota": "x"}, outro).status_code, 403)
        self.assertEqual(self.post(f"/listas/1/itens/{self.a}/mover", {"direcao": "baixo"}, outro).status_code, 403)

    def test_progresso_do_guia(self):
        self.post(f"/itens/{self.a}/status", {"status": "lido"})
        corpo = self.client.get("/listas?id=1").get_data(as_text=True)
        self.assertIn("1 de 3 lidos", corpo)

    def test_exige_csrf(self):
        resposta = self.client.post("/listas/1/descricao", data={"descricao": "x"})
        self.assertEqual(resposta.status_code, 400)


class DescobertaTeste(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.criar_item(titulo="Antigo")
        self.criar_item(titulo="Novo")

    def test_ordem_recentes(self):
        corpo = self.client.get("/acervo?ordem=recentes").get_data(as_text=True)
        grade = corpo[corpo.index('class="grade"') :]
        self.assertLess(grade.index("Novo"), grade.index("Antigo"))

    def test_ordem_invalida_volta_ao_padrao(self):
        self.assertEqual(self.client.get("/acervo?ordem=1; DROP TABLE item").status_code, 200)
        self.assertEqual(self.client.get("/acervo?ordem=aleatorio").status_code, 200)

    def test_ordem_por_nota(self):
        antigo = 1
        self.post(f"/itens/{antigo}/avaliacao", {"nota": "5"})
        corpo = self.client.get("/acervo?ordem=nota").get_data(as_text=True)
        grade = corpo[corpo.index('class="grade"') :]
        self.assertLess(grade.index("Antigo"), grade.index("Novo"))

    def test_sugestao_so_entre_quero_ler(self):
        corpo = self.client.get("/acervo").get_data(as_text=True)
        self.assertIn("Para explorar agora", corpo)
        self.post("/itens/1/status", {"status": "lido"})
        self.post("/itens/2/status", {"status": "lido"})
        self.assertNotIn("Para explorar agora", self.client.get("/acervo").get_data(as_text=True))

    def test_sugestao_some_com_filtro(self):
        self.assertNotIn("Para explorar agora", self.client.get("/acervo?q=Novo").get_data(as_text=True))


class MigracaoGuiaTeste(BaseTeste):
    def test_banco_antigo_ganha_colunas_novas(self):
        import os

        from app import create_app

        caminho = os.path.join(self.pasta.name, "antigo.db")
        banco = sqlite3.connect(caminho)
        banco.executescript(
            "CREATE TABLE lista (id INTEGER PRIMARY KEY, usuario_id INTEGER, nome TEXT);"
            "CREATE TABLE item_lista (lista_id INTEGER, item_id INTEGER, PRIMARY KEY (lista_id, item_id));"
        )
        banco.close()
        create_app({"TESTING": True, "SECRET_KEY": "chave-de-teste", "DATABASE": caminho})
        banco = sqlite3.connect(caminho)
        try:
            colunas = {coluna[1] for coluna in banco.execute("PRAGMA table_info(item_lista)")}
            self.assertTrue({"posicao", "nota"} <= colunas)
            self.assertIn("descricao", {coluna[1] for coluna in banco.execute("PRAGMA table_info(lista)")})
        finally:
            banco.close()
