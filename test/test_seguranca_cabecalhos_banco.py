"""Checklist de segurança: cabeçalhos, CORS e banco fechado (itens 8 e 19)."""

import os
import stat
import sys
import unittest

from app import create_app
from tests.base import BaseTeste


class TestCabecalhos(BaseTeste):
    def test_cabecalhos_em_pagina_publica_e_em_erro(self):
        for rota in ("/entrar", "/nao-existe"):
            h = self.client.get(rota).headers
            self.assertEqual(h["X-Content-Type-Options"], "nosniff")
            self.assertEqual(h["X-Frame-Options"], "DENY")
            self.assertEqual(h["Referrer-Policy"], "same-origin")
            self.assertEqual(h["Cross-Origin-Opener-Policy"], "same-origin")
            self.assertEqual(h["Cross-Origin-Resource-Policy"], "same-origin")
            self.assertIn("camera=()", h["Permissions-Policy"])
            self.assertEqual(h["Cache-Control"], "no-store", rota)

    def test_csp_bloqueia_script_de_fora_e_inline(self):
        csp = self.client.get("/entrar").headers["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("unsafe-eval", csp)
        for diretiva in ("frame-ancestors 'none'", "base-uri 'self'", "object-src 'none'", "form-action 'self'"):
            self.assertIn(diretiva, csp)

    def test_arquivos_estaticos_podem_usar_cache(self):
        resposta = self.client.get("/static/style.css")
        self.addCleanup(resposta.close)
        self.assertEqual(resposta.status_code, 200)
        self.assertNotEqual(resposta.headers.get("Cache-Control"), "no-store")

    def test_paginas_nao_trazem_script_ou_estilo_inline(self):
        self.logar()
        self.criar_item()
        for rota in ("/entrar", "/cadastro", "/acervo", "/itens/novo", "/listas", "/itens/1"):
            html = self.client.get(rota).get_data(as_text=True).lower()
            self.assertNotIn("<style", html, rota)
            self.assertNotIn(" style=", html, rota)
            self.assertNotIn(" onclick=", html, rota)
            self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)", rota)

    def test_cors_nenhum_site_de_fora_pode_ler_as_respostas(self):
        self.logar()
        resposta = self.client.get("/acervo", headers={"Origin": "https://site-malicioso.example"})
        self.assertNotIn("Access-Control-Allow-Origin", resposta.headers)
        pre_voo = self.client.open(
            "/itens/novo",
            method="OPTIONS",
            headers={
                "Origin": "https://site-malicioso.example",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertNotIn("Access-Control-Allow-Origin", pre_voo.headers)
        self.assertNotIn("Access-Control-Allow-Credentials", pre_voo.headers)


class TestHsts(unittest.TestCase):
    def app(self, seguro):
        return create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "chave-de-teste",
                "DATABASE": ":memory:",
                "SESSION_COOKIE_SECURE": seguro,
            }
        )

    def test_hsts_so_em_https_e_com_cookie_seguro(self):
        resposta = self.app(True).test_client().get("/entrar", base_url="https://exemplo.test")
        self.assertIn("max-age=31536000", resposta.headers["Strict-Transport-Security"])

    def test_sem_hsts_em_http(self):
        resposta = self.app(True).test_client().get("/entrar")
        self.assertNotIn("Strict-Transport-Security", resposta.headers)

    def test_cookie_de_sessao_secure_so_trafega_por_https(self):
        cliente = self.app(True).test_client()
        resposta = cliente.get("/entrar", base_url="https://exemplo.test")
        self.assertIn("Secure", resposta.headers["Set-Cookie"])


class TestBancoFechado(BaseTeste):
    def test_arquivo_do_banco_nao_e_servido_pela_web(self):
        nome = os.path.basename(self.app.config["DATABASE"])
        for caminho in (f"/{nome}", f"/static/{nome}", f"/instance/{nome}", "/static/../instance/hqs.db"):
            self.assertEqual(self.client.get(caminho).status_code, 404, caminho)

    def test_pasta_static_so_tem_arquivos_publicos(self):
        static = os.path.join(os.path.dirname(self.app.root_path), "app", "static")
        extensoes = {os.path.splitext(n)[1] for n in os.listdir(static)}
        self.assertTrue(extensoes <= {".css", ".js", ".png", ".ico", ".svg"}, extensoes)

    @unittest.skipIf(sys.platform.startswith("win"), "permissões Unix")
    def test_arquivo_do_banco_so_o_dono_le_e_grava(self):
        modo = stat.S_IMODE(os.stat(self.app.config["DATABASE"]).st_mode)
        self.assertEqual(modo, 0o600)

    @unittest.skipIf(sys.platform.startswith("win"), "permissões Unix")
    def test_pasta_criada_para_o_banco_e_privada(self):
        import tempfile

        with tempfile.TemporaryDirectory() as raiz:
            pasta = os.path.join(raiz, "dados")
            create_app({"TESTING": True, "SECRET_KEY": "x" * 20, "DATABASE": os.path.join(pasta, "a.db")})
            self.assertEqual(stat.S_IMODE(os.stat(pasta).st_mode), 0o700)

    def test_chaves_estrangeiras_ligadas(self):
        with self.app.app_context():
            from app.db import get_db

            self.assertEqual(get_db().execute("PRAGMA foreign_keys").fetchone()[0], 1)
