"""RF06: listas personalizadas."""

from tests.base import BaseTeste


class TestListas(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()

    def criar_lista(self, nome="Favoritos", client=None):
        r = self.post("/listas/nova", {"nome": nome}, client)
        self.assertEqual(r.status_code, 302)
        linhas = self.consulta("SELECT id FROM lista WHERE nome = ? ORDER BY id DESC", (nome,))
        return linhas[0]["id"] if linhas else None

    def adicionar(self, lista_id, item_id, client=None):
        return self.post("/listas/itens/adicionar", {"lista_id": lista_id, "item_id": item_id}, client)

    def itens_da_lista(self, lista_id):
        return [r["item_id"] for r in self.consulta("SELECT item_id FROM item_lista WHERE lista_id = ?", (lista_id,))]

    def test_criar_lista(self):
        lista_id = self.criar_lista("Clássicos")
        self.assertIsNotNone(lista_id)
        self.assertIn("Clássicos", self.client.get("/listas").get_data(as_text=True))

    def test_nome_vazio_ou_longo_e_recusado(self):
        self.post("/listas/nova", {"nome": "   "})
        self.post("/listas/nova", {"nome": "x" * 81})
        self.assertEqual(self.consulta("SELECT * FROM lista"), [])

    def test_nome_repetido_e_recusado_sem_diferenciar_maiusculas(self):
        self.criar_lista("Favoritos")
        self.post("/listas/nova", {"nome": "FAVORITOS"})
        self.assertEqual(len(self.consulta("SELECT * FROM lista")), 1)

    def test_dois_usuarios_podem_ter_listas_com_o_mesmo_nome(self):
        outra = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.criar_lista("Favoritos")
        self.criar_lista("Favoritos", outra)
        self.assertEqual(len(self.consulta("SELECT * FROM lista")), 2)

    def test_item_pode_estar_em_varias_listas(self):
        item = self.criar_item()
        a, b = self.criar_lista("A"), self.criar_lista("B")
        self.adicionar(a, item)
        self.adicionar(b, item)
        self.assertEqual(self.itens_da_lista(a), [item])
        self.assertEqual(self.itens_da_lista(b), [item])

    def test_adicionar_duas_vezes_nao_duplica(self):
        item = self.criar_item()
        lista = self.criar_lista()
        self.adicionar(lista, item)
        self.adicionar(lista, item)
        self.assertEqual(self.itens_da_lista(lista), [item])

    def test_remover_item_da_lista_mantem_o_item_no_acervo(self):
        item = self.criar_item()
        lista = self.criar_lista()
        self.adicionar(lista, item)
        self.post(f"/listas/{lista}/itens/{item}/remover")
        self.assertEqual(self.itens_da_lista(lista), [])
        self.assertEqual(len(self.consulta("SELECT * FROM item")), 1)

    def test_excluir_lista_nao_exclui_os_itens(self):
        item = self.criar_item()
        lista = self.criar_lista()
        self.adicionar(lista, item)
        r = self.post(f"/listas/{lista}/excluir")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.consulta("SELECT * FROM lista"), [])
        self.assertEqual(self.consulta("SELECT * FROM item_lista"), [])
        self.assertEqual(len(self.consulta("SELECT * FROM item")), 1)

    def test_excluir_item_remove_apenas_a_ligacao_com_as_listas(self):
        item = self.criar_item()
        lista = self.criar_lista()
        self.adicionar(lista, item)
        self.post(f"/itens/{item}/excluir")
        self.assertEqual(len(self.consulta("SELECT * FROM lista")), 1)
        self.assertEqual(self.consulta("SELECT * FROM item_lista"), [])

    def test_pagina_do_item_mostra_as_listas(self):
        item = self.criar_item()
        lista = self.criar_lista("Para o fim de semana")
        pagina = self.client.get(f"/itens/{item}").get_data(as_text=True)
        self.assertIn("Para o fim de semana", pagina)  # disponível para adicionar
        self.adicionar(lista, item)
        pagina = self.client.get(f"/itens/{item}").get_data(as_text=True)
        self.assertIn("Remover", pagina)

    def test_listagem_conta_itens_de_cada_lista(self):
        lista = self.criar_lista("Cheia")
        for titulo in ("A", "B"):
            self.adicionar(lista, self.criar_item(titulo=titulo))
        self.assertIn("2 itens", self.client.get(f"/listas?id={lista}").get_data(as_text=True))


class TestListasIsolamento(BaseTeste):
    def setUp(self):
        super().setUp()
        self.ana = self.novo_cliente_logado("Ana", "ana@exemplo.com")
        self.bia = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.post("/listas/nova", {"nome": "Da Ana"}, self.ana)
        self.lista_ana = self.consulta("SELECT id FROM lista")[0]["id"]
        self.item_ana = self.criar_item(client=self.ana, titulo="Item da Ana")
        self.item_bia = self.criar_item(client=self.bia, titulo="Item da Bia")

    def test_outro_usuario_nao_ve_nem_altera_a_lista(self):
        self.assertEqual(self.bia.get(f"/listas?id={self.lista_ana}").status_code, 403)
        self.assertEqual(self.post(f"/listas/{self.lista_ana}/excluir", None, self.bia).status_code, 403)
        self.assertEqual(len(self.consulta("SELECT * FROM lista")), 1)

    def test_nao_e_possivel_colocar_item_de_outro_usuario_na_propria_lista(self):
        r = self.post("/listas/itens/adicionar", {"lista_id": self.lista_ana, "item_id": self.item_bia}, self.ana)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.consulta("SELECT * FROM item_lista"), [])

    def test_nao_e_possivel_colocar_item_proprio_na_lista_de_outro(self):
        r = self.post("/listas/itens/adicionar", {"lista_id": self.lista_ana, "item_id": self.item_bia}, self.bia)
        self.assertEqual(r.status_code, 403)

    def test_dados_ausentes_retornam_400(self):
        self.assertEqual(self.post("/listas/itens/adicionar", {}, self.ana).status_code, 400)

    def test_paginas_de_listas_exigem_login(self):
        r = self.app.test_client().get("/listas")
        self.assertEqual(r.status_code, 302)
