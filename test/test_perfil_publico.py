"""Perfil com estatísticas e páginas públicas (perfil e listas compartilháveis)."""

from unittest import mock

from tests.base import BaseTeste


class TestEstatisticas(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()

    def test_perfil_vazio(self):
        pagina = self.client.get("/perfil").get_data(as_text=True)
        self.assertIn("Nenhum item avaliado ainda", pagina)

    def test_numeros_do_acervo(self):
        a = self.criar_item(titulo="A", tipo="HQ", total="10")
        b = self.criar_item(titulo="B", tipo="livro")
        self.criar_item(titulo="C", tipo="série")
        with mock.patch("app.leituras.hoje", return_value="2026-03-01"):
            self.post(f"/itens/{a}/status", {"status": "lido"})
            self.post(f"/itens/{b}/status", {"status": "lendo"})
        self.post(f"/itens/{a}/avaliacao", {"nota": "5"})
        self.post(f"/itens/{b}/avaliacao", {"nota": "3"})
        self.post(f"/itens/{a}/favorito")
        from app import estatisticas

        with self.app.app_context():
            from app.db import get_db

            with mock.patch("app.leituras.hoje", return_value="2026-07-01"):
                est = estatisticas.calcular(get_db(), 1)
        self.assertEqual(est["total"], 3)
        self.assertEqual(est["por_status"], {"quero ler": 1, "lendo": 1, "lido": 1})
        self.assertEqual(est["por_tipo"], {"HQ": 1, "livro": 1, "série": 1})
        self.assertEqual(est["media"], 4.0)
        self.assertEqual(est["notas"][5], 1)
        self.assertEqual(est["avaliados"], 2)
        self.assertEqual(est["favoritos"], 1)
        self.assertEqual(est["lidos_no_ano"], 1)
        self.assertEqual(est["leituras"], 2)
        self.assertEqual(self.client.get("/perfil").status_code, 200)

    def test_lidos_do_ano_ignora_outros_anos(self):
        a = self.criar_item()
        with mock.patch("app.leituras.hoje", return_value="2025-12-31"):
            self.post(f"/itens/{a}/status", {"status": "lido"})
        from app import estatisticas

        with self.app.app_context():
            from app.db import get_db

            with mock.patch("app.leituras.hoje", return_value="2026-01-02"):
                self.assertEqual(estatisticas.calcular(get_db(), 1)["lidos_no_ano"], 0)

    def test_estatisticas_so_contam_os_proprios_itens(self):
        self.criar_item()
        outro = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.assertIn("Nenhum item avaliado", outro.get("/perfil").get_data(as_text=True))

    def test_perfil_exige_login(self):
        self.assertEqual(self.app.test_client().get("/perfil").status_code, 302)


class TestPerfilPublico(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.segredo = self.criar_item(titulo="Segredo Constrangedor")
        self.post(f"/itens/{self.segredo}/avaliacao", {"nota": "1", "resenha": "Odiei esta resenha privada"})
        self.fav = self.criar_item(titulo="Favorito Público")
        self.post(f"/itens/{self.fav}/favorito")
        self.anonimo = self.app.test_client()

    def token(self):
        self.post("/perfil/publico")
        return self.consulta("SELECT token_publico FROM usuario")[0][0]

    def test_perfil_privado_por_padrao_responde_404(self):
        self.assertEqual(self.anonimo.get("/u/qualquer").status_code, 404)
        self.post("/perfil/publico")
        self.post("/perfil/publico")  # voltou a privado
        token = self.consulta("SELECT token_publico FROM usuario")[0][0]
        self.assertEqual(self.anonimo.get(f"/u/{token}").status_code, 404)

    def test_perfil_publico_mostra_so_o_que_foi_liberado(self):
        token = self.token()
        r = self.anonimo.get(f"/u/{token}")
        self.assertEqual(r.status_code, 200)
        pagina = r.get_data(as_text=True)
        self.assertIn("Ana", pagina)
        self.assertIn("Favorito Público", pagina)
        for privado in ("Segredo Constrangedor", "Odiei", "ana@exemplo.com"):
            self.assertNotIn(privado, pagina)

    def test_religar_mantem_o_mesmo_link(self):
        primeiro = self.token()
        self.post("/perfil/publico")
        self.post("/perfil/publico")
        self.assertEqual(self.consulta("SELECT token_publico FROM usuario")[0][0], primeiro)

    def test_token_e_longo_e_unico(self):
        token = self.token()
        self.assertGreaterEqual(len(token), 12)
        cliente = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.post("/perfil/publico", client=cliente)
        tokens = {linha[0] for linha in self.consulta("SELECT token_publico FROM usuario")}
        self.assertEqual(len(tokens), 2)

    def test_nome_com_html_e_escapado(self):
        cliente = self.novo_cliente_logado("<script>alert(1)</script>", "xss@exemplo.com")
        self.post("/perfil/publico", client=cliente)
        token = self.consulta("SELECT token_publico FROM usuario WHERE email = 'xss@exemplo.com'")[0][0]
        pagina = self.anonimo.get(f"/u/{token}").get_data(as_text=True)
        self.assertNotIn("<script>alert(1)", pagina)
        self.assertIn("&lt;script&gt;", pagina)

    def test_alternar_exige_login_e_csrf(self):
        self.assertEqual(self.post("/perfil/publico", client=self.anonimo).status_code, 302)
        self.assertEqual(self.client.post("/perfil/publico").status_code, 400)
        self.assertEqual(self.consulta("SELECT perfil_publico FROM usuario")[0][0], 0)


class TestListaPublica(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.post("/listas/nova", {"nome": "Para Compartilhar"})
        self.item = self.criar_item(titulo="Watchmen", tipo="HQ")
        self.post(f"/itens/{self.item}/avaliacao", {"nota": "5", "resenha": "Obra-prima privada"})
        self.post("/listas/itens/adicionar", {"lista_id": "1", "item_id": str(self.item)})
        self.anonimo = self.app.test_client()

    def publicar(self):
        self.post("/listas/1/publica")
        return self.consulta("SELECT token FROM lista")[0][0]

    def test_lista_privada_por_padrao(self):
        self.assertEqual(self.anonimo.get("/l/abc").status_code, 404)
        self.assertIsNone(self.consulta("SELECT token FROM lista")[0][0])

    def test_lista_publica_abre_sem_login_e_nao_vaza_dados_privados(self):
        token = self.publicar()
        r = self.anonimo.get(f"/l/{token}")
        self.assertEqual(r.status_code, 200)
        pagina = r.get_data(as_text=True)
        self.assertIn("Para Compartilhar", pagina)
        self.assertIn("Watchmen", pagina)
        self.assertNotIn("Obra-prima privada", pagina)
        self.assertNotIn("ana@exemplo.com", pagina)

    def test_voltar_a_privada_derruba_o_link_e_religar_reativa(self):
        token = self.publicar()
        self.post("/listas/1/publica")
        self.assertEqual(self.anonimo.get(f"/l/{token}").status_code, 404)
        self.post("/listas/1/publica")
        self.assertEqual(self.anonimo.get(f"/l/{token}").status_code, 200)

    def test_link_aparece_na_pagina_de_listas(self):
        token = self.publicar()
        self.assertIn(f"/l/{token}", self.client.get("/listas?id=1").get_data(as_text=True))

    def test_so_o_dono_compartilha(self):
        outro = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.assertEqual(self.post("/listas/1/publica", client=outro).status_code, 403)
        self.assertEqual(self.post("/listas/1/publica", client=self.anonimo).status_code, 302)
        self.assertEqual(self.consulta("SELECT publica FROM lista")[0][0], 0)

    def test_perfil_publico_lista_so_as_listas_publicas(self):
        self.post("/listas/nova", {"nome": "Lista Secreta"})
        token_lista = self.publicar()
        self.post("/perfil/publico")
        token = self.consulta("SELECT token_publico FROM usuario")[0][0]
        pagina = self.anonimo.get(f"/u/{token}").get_data(as_text=True)
        self.assertIn("Para Compartilhar", pagina)
        self.assertIn(f"/l/{token_lista}", pagina)
        self.assertNotIn("Lista Secreta", pagina)

    def test_excluir_a_lista_derruba_o_link(self):
        token = self.publicar()
        self.post("/listas/1/excluir")
        self.assertEqual(self.anonimo.get(f"/l/{token}").status_code, 404)

    def test_paginas_publicas_mantem_cabecalhos_de_seguranca(self):
        token = self.publicar()
        h = self.anonimo.get(f"/l/{token}").headers
        self.assertIn("frame-ancestors 'none'", h["Content-Security-Policy"])
        self.assertEqual(h["Cache-Control"], "no-store")
