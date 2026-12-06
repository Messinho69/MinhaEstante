"""RF04 e RF05: progresso, nota e resenha."""

from tests.base import BaseTeste


class TestProgresso(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.item_id = self.criar_item(titulo="Saga", total="40")

    def item(self):
        return self.consulta("SELECT * FROM item WHERE id = ?", (self.item_id,))[0]

    def progresso(self, valor):
        return self.post(f"/itens/{self.item_id}/progresso", {"progresso": valor})

    def test_progresso_valido_e_salvo(self):
        self.progresso("12")
        self.assertEqual(self.item()["progresso"], 12)

    def test_progresso_maior_que_o_total_e_recusado(self):
        self.progresso("12")
        r = self.progresso("41")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.item()["progresso"], 12)
        pagina = self.client.get(f"/itens/{self.item_id}").get_data(as_text=True)
        self.assertIn("não pode ser maior que o total", pagina)

    def test_progresso_negativo_ou_nao_numerico_e_recusado(self):
        self.progresso("12")
        for ruim in ("-1", "abc", "3.5", ""):
            self.progresso(ruim)
            self.assertEqual(self.item()["progresso"], 12, ruim)

    def test_progresso_igual_ao_total_marca_como_lido(self):
        self.progresso("40")
        self.assertEqual(self.item()["status"], "lido")

    def test_primeiro_progresso_muda_de_quero_ler_para_lendo(self):
        self.progresso("5")
        self.assertEqual(self.item()["status"], "lendo")

    def test_voltar_atras_em_item_lido_passa_para_lendo(self):
        self.progresso("40")
        self.progresso("30")
        self.assertEqual(self.item()["status"], "lendo")

    def test_item_sem_total_aceita_qualquer_progresso_nao_negativo(self):
        sem_total = self.criar_item(titulo="Série longa", tipo="série")
        self.post(f"/itens/{sem_total}/progresso", {"progresso": "250"})
        linha = self.consulta("SELECT progresso, status FROM item WHERE id = ?", (sem_total,))[0]
        self.assertEqual((linha["progresso"], linha["status"]), (250, "lendo"))

    def test_nao_e_possivel_reduzir_o_total_abaixo_do_progresso(self):
        self.progresso("30")
        self.post(f"/itens/{self.item_id}/editar", {"titulo": "Saga", "tipo": "livro", "total": "20"})
        self.assertEqual(self.item()["total"], 40)

    def test_detalhe_mostra_barra_de_progresso(self):
        self.progresso("10")
        pagina = self.client.get(f"/itens/{self.item_id}").get_data(as_text=True)
        self.assertIn('<progress class="barra barra-detalhe" value="10" max="40"', pagina)
        self.assertIn("10 de 40", pagina)


class TestAvaliacao(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.item_id = self.criar_item()

    def item(self):
        return self.consulta("SELECT nota, resenha FROM item WHERE id = ?", (self.item_id,))[0]

    def avaliar(self, nota, resenha=""):
        return self.post(f"/itens/{self.item_id}/avaliacao", {"nota": nota, "resenha": resenha})

    def test_nota_e_resenha_validas_sao_salvas(self):
        self.avaliar("4", "Muito bom")
        linha = self.item()
        self.assertEqual((linha["nota"], linha["resenha"]), (4, "Muito bom"))

    def test_notas_de_1_a_5_sao_aceitas(self):
        for nota in range(1, 6):
            self.avaliar(str(nota))
            self.assertEqual(self.item()["nota"], nota)

    def test_notas_fora_do_intervalo_sao_recusadas(self):
        self.avaliar("3")
        for ruim in ("0", "6", "-2", "abc", "2.5"):
            self.avaliar(ruim, "texto novo")
            self.assertEqual(self.item()["nota"], 3, ruim)
            self.assertIsNone(self.item()["resenha"], ruim)

    def test_resenha_de_500_caracteres_e_aceita_e_501_e_recusada(self):
        self.avaliar("5", "a" * 500)
        self.assertEqual(len(self.item()["resenha"]), 500)
        self.avaliar("5", "b" * 501)
        self.assertEqual(self.item()["resenha"], "a" * 500)

    def test_nota_vazia_remove_a_nota(self):
        self.avaliar("4", "ok")
        self.avaliar("", "ok")
        self.assertIsNone(self.item()["nota"])

    def test_nota_aparece_na_listagem(self):
        self.avaliar("5")
        self.assertIn("Nota 5 de 5", self.client.get("/acervo").get_data(as_text=True))

    def test_outro_usuario_nao_pode_avaliar(self):
        outra = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        r = self.post(f"/itens/{self.item_id}/avaliacao", {"nota": "1"}, outra)
        self.assertEqual(r.status_code, 403)
        self.assertIsNone(self.item()["nota"])
