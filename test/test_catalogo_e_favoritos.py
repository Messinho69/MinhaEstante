"""Inspirado no Gibizin: favoritos e catálogo em três níveis (obra > fase > publicação)."""

import os
import sqlite3

from app import create_app
from tests.base import BaseTeste


class TestFavoritos(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()
        self.id = self.criar_item()

    def test_favoritar_e_desfavoritar(self):
        self.post(f"/itens/{self.id}/favorito")
        self.assertEqual(self.consulta("SELECT favorito FROM item")[0][0], 1)
        pagina = self.client.get(f"/itens/{self.id}").get_data(as_text=True)
        self.assertIn('aria-pressed="true"', pagina)
        self.assertIn("Favorito</button>", pagina)
        self.post(f"/itens/{self.id}/favorito")
        self.assertEqual(self.consulta("SELECT favorito FROM item")[0][0], 0)

    def test_filtro_so_favoritos(self):
        outro = self.criar_item(titulo="Sandman")
        self.post(f"/itens/{outro}/favorito")
        pagina = self.client.get("/acervo?favoritos=1").get_data(as_text=True)
        self.assertIn("<h3>Sandman</h3>", pagina)
        self.assertNotIn("<h3>Duna</h3>", pagina)

    def test_coracao_aparece_no_cartao(self):
        self.post(f"/itens/{self.id}/favorito")
        self.assertIn('aria-label="Favorito"', self.client.get("/acervo").get_data(as_text=True))

    def test_nao_favorita_item_de_outra_pessoa(self):
        outro = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.assertEqual(self.post(f"/itens/{self.id}/favorito", client=outro).status_code, 403)
        self.assertEqual(self.consulta("SELECT favorito FROM item")[0][0], 0)

    def test_favoritar_exige_login_e_csrf(self):
        anonimo = self.app.test_client()
        self.assertEqual(self.post(f"/itens/{self.id}/favorito", client=anonimo).status_code, 302)
        self.assertEqual(self.client.post(f"/itens/{self.id}/favorito").status_code, 400)


class TestCatalogoTresNiveis(BaseTeste):
    def setUp(self):
        super().setUp()
        self.logar()

    def novo(self, **campos):
        return self.criar_item(**campos)

    def test_salva_obra_fase_formato_e_editora(self):
        i = self.novo(
            titulo="Terra Um",
            tipo="HQ",
            obra="Lanterna Verde",
            fase="Geoff Johns",
            formato="encadernado",
            editora="Panini",
        )
        linha = self.consulta("SELECT obra, fase, formato, editora FROM item WHERE id = ?", (i,))[0]
        self.assertEqual(tuple(linha), ("Lanterna Verde", "Geoff Johns", "encadernado", "Panini"))
        pagina = self.client.get(f"/itens/{i}").get_data(as_text=True)
        self.assertIn("Lanterna Verde", pagina)
        self.assertIn("Geoff Johns", pagina)
        self.assertIn("encadernado", pagina)

    def test_campos_sao_opcionais(self):
        self.novo(titulo="Solto", tipo="HQ")
        self.assertIsNone(self.consulta("SELECT obra FROM item")[0][0])

    def test_validacoes(self):
        for campos in ({"fase": "Sem obra"}, {"obra": "x" * 101}, {"formato": "inventado"}, {"editora": "x" * 101}):
            r = self.post("/itens/novo", {"titulo": "A", "tipo": "HQ", **campos})
            self.assertEqual(r.status_code, 400, campos)
        self.assertEqual(self.consulta("SELECT COUNT(*) FROM item")[0][0], 0)

    def test_edicao_atualiza_os_campos(self):
        i = self.novo(obra="Sandman")
        self.post(f"/itens/{i}/editar", {"titulo": "Duna", "tipo": "livro", "obra": "Dune", "fase": "Clássicos"})
        self.assertEqual(tuple(self.consulta("SELECT obra, fase FROM item")[0]), ("Dune", "Clássicos"))

    def test_pagina_obras_agrupa_por_obra_e_fase(self):
        self.novo(titulo="Terra Um", tipo="HQ", obra="Lanterna Verde", fase="Geoff Johns")
        self.novo(titulo="Renascimento", tipo="HQ", obra="Lanterna Verde", fase="Geoff Johns")
        self.novo(titulo="Corpo", tipo="HQ", obra="Lanterna Verde", fase="Hal Jordan")
        self.novo(titulo="Sem obra", tipo="HQ")
        pagina = self.client.get("/obras").get_data(as_text=True)
        self.assertEqual(pagina.count("<h2>"), 1)
        self.assertIn("Geoff Johns", pagina)
        self.assertIn("Hal Jordan", pagina)
        self.assertNotIn("Sem obra", pagina)

    def test_filtro_por_obra_e_isolamento_entre_usuarios(self):
        self.novo(titulo="Terra Um", tipo="HQ", obra="Lanterna Verde")
        self.novo(titulo="Watchmen", tipo="HQ", obra="Watchmen")
        pagina = self.client.get("/acervo?obra=Lanterna+Verde").get_data(as_text=True)
        self.assertIn("<h3>Terra Um</h3>", pagina)
        self.assertNotIn("<h3>Watchmen</h3>", pagina)
        outro = self.novo_cliente_logado("Bia", "bia@exemplo.com")
        self.assertNotIn("Lanterna Verde", outro.get("/obras").get_data(as_text=True))

    def test_obras_exige_login(self):
        self.assertEqual(self.app.test_client().get("/obras").status_code, 302)


class TestMigracao(BaseTeste):
    def test_banco_antigo_ganha_as_colunas_novas_sem_perder_dados(self):
        caminho = os.path.join(self.pasta.name, "antigo.db")
        banco = sqlite3.connect(caminho)
        banco.executescript(
            """
            CREATE TABLE usuario (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE, senha_hash TEXT NOT NULL,
                criado_em TEXT NOT NULL DEFAULT (datetime('now')));
            CREATE TABLE item (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id INTEGER NOT NULL,
                tipo TEXT NOT NULL, titulo TEXT NOT NULL, autor TEXT, sinopse TEXT, capa_url TEXT,
                status TEXT NOT NULL DEFAULT 'quero ler', total INTEGER, progresso INTEGER NOT NULL DEFAULT 0,
                nota INTEGER, resenha TEXT);
            CREATE TABLE lista (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id INTEGER NOT NULL, nome TEXT NOT NULL);
            INSERT INTO usuario (nome, email, senha_hash) VALUES ('Ana', 'ana@x.com', 'h');
            INSERT INTO item (usuario_id, tipo, titulo) VALUES (1, 'HQ', 'Antigo');
            INSERT INTO lista (usuario_id, nome) VALUES (1, 'Minha');
            """
        )
        banco.commit()
        banco.close()

        app = create_app({"TESTING": True, "SECRET_KEY": "x", "DATABASE": caminho})
        with app.app_context():
            from app.db import get_db

            db = get_db()
            item = db.execute("SELECT titulo, favorito, obra FROM item").fetchone()
            self.assertEqual((item["titulo"], item["favorito"], item["obra"]), ("Antigo", 0, None))
            self.assertEqual(db.execute("SELECT publica FROM lista").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT perfil_publico FROM usuario").fetchone()[0], 0)
            db.execute("SELECT * FROM leitura")  # tabela nova criada
        create_app({"TESTING": True, "SECRET_KEY": "x", "DATABASE": caminho})  # rodar de novo não quebra
