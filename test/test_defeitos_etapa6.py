"""Regressão dos defeitos achados na Etapa 6 (ver relatório de defeitos)."""

from tests.base import BaseTeste

GIGANTE = "99999999999999999999"  # não cabe em um inteiro do SQLite


class IdsGigantesTeste(BaseTeste):
    """D01: ids acima do limite do SQLite davam erro 500; agora são 404."""

    def setUp(self):
        super().setUp()
        self.logar()
        self.criar_item(titulo="Duna")
        self.post("/listas/nova", {"nome": "Minha"})

    def test_paginas_com_id_gigante_dao_404(self):
        for url in (f"/itens/{GIGANTE}", f"/listas?id={GIGANTE}"):
            self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_acoes_com_id_gigante_dao_404(self):
        for url in (
            f"/itens/{GIGANTE}/status",
            f"/itens/{GIGANTE}/excluir",
            f"/listas/{GIGANTE}/excluir",
            f"/leituras/{GIGANTE}/excluir",
            f"/listas/{GIGANTE}/descricao",
        ):
            self.assertEqual(self.post(url, {"status": "lido"}).status_code, 404, url)

    def test_adicionar_com_ids_gigantes(self):
        resposta = self.post("/listas/itens/adicionar", {"lista_id": GIGANTE, "item_id": GIGANTE})
        self.assertEqual(resposta.status_code, 404)

    def test_id_zero_e_negativo_dao_404(self):
        self.assertEqual(self.client.get("/itens/0").status_code, 404)
        self.assertEqual(self.client.get("/listas?id=-5").status_code, 404)


class TextoLongoTeste(BaseTeste):
    """D02: textos sem espaços estouravam a largura da tela; o CSS precisa permitir quebra."""

    def test_css_permite_quebrar_palavras_longas(self):
        css = self.client.get("/static/style.css").get_data(as_text=True)
        self.assertIn("overflow-wrap: anywhere", css)
        self.assertIn("min-width: 0", css)
