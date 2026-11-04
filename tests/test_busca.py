"""RF07: busca por título e filtros combinados."""
from tests.base import BaseTeste


class TestBuscaEFiltros(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.watchmen = self.criar_item(titulo="Watchmen", tipo="HQ", total="12")
        self.duna = self.criar_item(titulo="Duna", tipo="livro")
        self.the_boys = self.criar_item(titulo="The Boys", tipo="série")
        self.espaco = self.criar_item(titulo="Édipo Rei", tipo="livro")
        self.post(f"/itens/{self.watchmen}/status", {"status": "lido"})
        self.post(f"/itens/{self.duna}/status", {"status": "lendo"})
        self.post(f"/itens/{self.watchmen}/avaliacao", {"nota": "5"})
        self.post(f"/itens/{self.duna}/avaliacao", {"nota": "3"})

    def buscar(self, **filtros):
        r = self.client.get("/acervo", query_string=filtros)
        self.assertEqual(r.status_code, 200)
        texto = r.get_data(as_text=True)
        return {t for t in ("Watchmen", "Duna", "The Boys", "Édipo Rei") if f"<h3>{t}</h3>" in texto}, texto

    def test_sem_filtros_mostra_tudo(self):
        achados, _ = self.buscar()
        self.assertEqual(achados, {"Watchmen", "Duna", "The Boys", "Édipo Rei"})

    def test_busca_por_parte_do_titulo(self):
        self.assertEqual(self.buscar(q="atch")[0], {"Watchmen"})

    def test_busca_ignora_maiusculas_e_minusculas(self):
        self.assertEqual(self.buscar(q="DUNA")[0], {"Duna"})
        self.assertEqual(self.buscar(q="the boys")[0], {"The Boys"})

    def test_busca_ignora_maiusculas_acentuadas(self):
        self.assertEqual(self.buscar(q="édipo")[0], {"Édipo Rei"})
        self.assertEqual(self.buscar(q="ÉDIPO")[0], {"Édipo Rei"})

    def test_filtro_por_tipo(self):
        self.assertEqual(self.buscar(tipo="livro")[0], {"Duna", "Édipo Rei"})
        self.assertEqual(self.buscar(tipo="série")[0], {"The Boys"})

    def test_filtro_por_status(self):
        self.assertEqual(self.buscar(status="lido")[0], {"Watchmen"})
        self.assertEqual(self.buscar(status="lendo")[0], {"Duna"})
        self.assertEqual(self.buscar(status="quero ler")[0], {"The Boys", "Édipo Rei"})

    def test_filtro_por_nota(self):
        self.assertEqual(self.buscar(nota="5")[0], {"Watchmen"})
        self.assertEqual(self.buscar(nota="3")[0], {"Duna"})
        self.assertEqual(self.buscar(nota="1")[0], set())

    def test_filtros_combinados(self):
        self.assertEqual(self.buscar(tipo="livro", status="lendo")[0], {"Duna"})
        self.assertEqual(self.buscar(tipo="HQ", status="lendo")[0], set())
        self.assertEqual(self.buscar(q="u", tipo="livro", nota="3")[0], {"Duna"})

    def test_sem_resultado_mostra_mensagem(self):
        achados, texto = self.buscar(q="inexistente")
        self.assertEqual(achados, set())
        self.assertIn("Nenhum item encontrado", texto)

    def test_caracteres_curinga_sao_tratados_como_texto(self):
        self.criar_item(titulo="100% Real")
        self.assertEqual(self.buscar(q="%")[0], set())
        _, texto = self.buscar(q="100%")
        self.assertIn("<h3>100% Real</h3>", texto)
        self.assertEqual(self.buscar(q="_")[0], set())

    def test_valores_invalidos_de_filtro_sao_ignorados(self):
        achados, _ = self.buscar(tipo="filme", status="abandonado", nota="9")
        self.assertEqual(achados, {"Watchmen", "Duna", "The Boys", "Édipo Rei"})

    def test_aspas_e_injecao_de_sql_na_busca_nao_quebram(self):
        for q in ("'", "\" OR 1=1 --", "'; DROP TABLE item; --"):
            self.assertEqual(self.client.get("/acervo", query_string={"q": q}).status_code, 200)
        self.assertEqual(len(self.consulta("SELECT * FROM item")), 4)  # a tabela continua intacta

    def test_busca_nao_mostra_itens_de_outro_usuario(self):
        outra = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.criar_item(client=outra, titulo="Duna da Bia")
        texto = self.client.get("/acervo", query_string={"q": "duna"}).get_data(as_text=True)
        self.assertNotIn("Duna da Bia", texto)
