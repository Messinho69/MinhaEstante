"""Diário de leitura: preenchido sozinho pelo status e registrável à mão."""

from unittest import mock

from tests.base import BaseTeste


def leituras(teste):
    return [tuple(linha) for linha in teste.consulta("SELECT inicio, fim FROM leitura ORDER BY id")]


class TestDiarioAutomatico(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.id = self.criar_item(total="10")

    def com_data(self, dia):
        return mock.patch("app.leituras.hoje", return_value=dia)

    def test_ficar_lendo_abre_uma_leitura(self):
        with self.com_data("2026-11-01"):
            self.post(f"/itens/{self.id}/status", {"status": "lendo"})
        self.assertEqual(leituras(self), [("2026-11-01", None)])

    def test_terminar_fecha_a_leitura_aberta(self):
        with self.com_data("2026-11-01"):
            self.post(f"/itens/{self.id}/status", {"status": "lendo"})
        with self.com_data("2026-11-05"):
            self.post(f"/itens/{self.id}/status", {"status": "lido"})
        self.assertEqual(leituras(self), [("2026-11-01", "2026-11-05")])

    def test_marcar_lido_direto_registra_um_dia(self):
        with self.com_data("2026-11-03"):
            self.post(f"/itens/{self.id}/status", {"status": "lido"})
        self.assertEqual(leituras(self), [("2026-11-03", "2026-11-03")])

    def test_repetir_o_mesmo_status_nao_duplica(self):
        for _ in range(3):
            self.post(f"/itens/{self.id}/status", {"status": "lendo"})
        self.assertEqual(len(leituras(self)), 1)

    def test_releitura_cria_nova_leitura(self):
        with self.com_data("2026-01-01"):
            self.post(f"/itens/{self.id}/status", {"status": "lido"})
        with self.com_data("2026-06-01"):
            self.post(f"/itens/{self.id}/status", {"status": "lendo"})
        self.assertEqual(leituras(self), [("2026-01-01", "2026-01-01"), ("2026-06-01", None)])

    def test_progresso_tambem_alimenta_o_diario(self):
        with self.com_data("2026-11-02"):
            self.post(f"/itens/{self.id}/progresso", {"progresso": "3"})
        with self.com_data("2026-11-09"):
            self.post(f"/itens/{self.id}/progresso", {"progresso": "10"})
        self.assertEqual(leituras(self), [("2026-11-02", "2026-11-09")])

    def test_quero_ler_nao_cria_leitura(self):
        self.post(f"/itens/{self.id}/status", {"status": "quero ler"})
        self.assertEqual(leituras(self), [])

    def test_excluir_o_item_apaga_o_diario(self):
        self.post(f"/itens/{self.id}/status", {"status": "lendo"})
        self.post(f"/itens/{self.id}/excluir")
        self.assertEqual(leituras(self), [])


class TestDiarioManual(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.id = self.criar_item()

    def registrar(self, **campos):
        dados = {"inicio": "2026-01-10", "fim": "2026-01-20"}
        dados.update(campos)
        return self.post(f"/itens/{self.id}/leituras", dados)

    def test_registra_leitura_com_anotacao(self):
        with mock.patch("app.leituras.hoje", return_value="2026-11-07"):
            self.registrar(anotacao="Primeira vez")
        linha = self.consulta("SELECT inicio, fim, anotacao FROM leitura")[0]
        self.assertEqual(tuple(linha), ("2026-01-10", "2026-01-20", "Primeira vez"))

    def test_termino_em_branco_significa_lendo(self):
        with mock.patch("app.leituras.hoje", return_value="2026-11-07"):
            self.registrar(fim="")
        self.assertIsNone(self.consulta("SELECT fim FROM leitura")[0][0])

    def test_datas_invalidas_sao_recusadas(self):
        with mock.patch("app.leituras.hoje", return_value="2026-11-07"):
            for campos in (
                {"inicio": ""},
                {"inicio": "31/12/2026"},
                {"inicio": "2026-12-01", "fim": ""},  # futuro
                {"fim": "2026-01-05"},  # antes do início
                {"fim": "2026-12-31"},  # futuro
                {"fim": "nunca"},
                {"anotacao": "x" * 301},
            ):
                self.registrar(**campos)
        self.assertEqual(self.consulta("SELECT COUNT(*) FROM leitura")[0][0], 0)

    def test_pagina_do_diario_lista_do_mais_recente_ao_mais_antigo(self):
        outro = self.criar_item(titulo="Sandman")
        with mock.patch("app.leituras.hoje", return_value="2026-11-07"):
            self.registrar(inicio="2026-01-01", fim="2026-01-02")
            self.post(f"/itens/{outro}/leituras", {"inicio": "2026-05-01", "fim": "2026-05-09"})
        pagina = self.client.get("/diario").get_data(as_text=True)
        self.assertLess(pagina.index("Sandman"), pagina.index("Duna"))

    def test_remover_registro(self):
        with mock.patch("app.leituras.hoje", return_value="2026-11-07"):
            self.registrar()
        leitura_id = self.consulta("SELECT id FROM leitura")[0][0]
        self.post(f"/leituras/{leitura_id}/excluir")
        self.assertEqual(self.consulta("SELECT COUNT(*) FROM leitura")[0][0], 0)

    def test_nao_mexe_no_diario_de_outra_pessoa(self):
        with mock.patch("app.leituras.hoje", return_value="2026-11-07"):
            self.registrar()
        leitura_id = self.consulta("SELECT id FROM leitura")[0][0]
        outro = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.assertEqual(self.post(f"/leituras/{leitura_id}/excluir", client=outro).status_code, 403)
        self.assertEqual(
            self.post(f"/itens/{self.id}/leituras", {"inicio": "2026-01-01"}, client=outro).status_code, 403
        )
        self.assertNotIn("Duna", outro.get("/diario").get_data(as_text=True))
        self.assertEqual(self.consulta("SELECT COUNT(*) FROM leitura")[0][0], 1)

    def test_exige_login(self):
        anonimo = self.app.test_client()
        self.assertEqual(anonimo.get("/diario").status_code, 302)
        self.assertEqual(
            self.post(f"/itens/{self.id}/leituras", {"inicio": "2026-01-01"}, client=anonimo).status_code, 302
        )

    def test_detalhe_mostra_o_diario(self):
        with mock.patch("app.leituras.hoje", return_value="2026-11-07"):
            self.registrar(anotacao="Releitura")
        pagina = self.client.get(f"/itens/{self.id}").get_data(as_text=True)
        self.assertIn("2026-01-10", pagina)
        self.assertIn("Releitura", pagina)
