"""Itens de implantação que dá para verificar sem servidor: backup/restauração e proxy HTTPS."""

import importlib.util
import os
import sqlite3
import tempfile
import time
import unittest
from datetime import datetime, timedelta

from app import create_app
from tests.base import BaseTeste


def carregar(nome):
    caminho = os.path.join(os.path.dirname(__file__), "..", "deploy", nome + ".py")
    spec = importlib.util.spec_from_file_location(nome, caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class BackupTeste(BaseTeste):
    """RNF05: backup diário e restauração com os dados recuperados corretamente."""

    def setUp(self):
        super().setUp()
        self.backup = carregar("backup")
        self.restaurar = carregar("restaurar")
        self.logar()
        self.criar_item(titulo="Duna")
        self.criar_item(titulo="Watchmen", tipo="HQ")
        self.banco = self.app.config["DATABASE"]
        self.destino = os.path.join(self.pasta.name, "backups")

    def titulos(self, caminho):
        conexao = sqlite3.connect(caminho)
        try:
            return [linha[0] for linha in conexao.execute("SELECT titulo FROM item ORDER BY id")]
        finally:
            conexao.close()

    def test_backup_cria_copia_integra_com_modo_600(self):
        caminho = self.backup.fazer_backup(self.banco, self.destino)
        self.assertEqual(self.titulos(caminho), ["Duna", "Watchmen"])
        self.assertEqual(oct(os.stat(caminho).st_mode & 0o777), "0o600")

    def test_restauracao_recupera_os_dados_apagados(self):
        caminho = self.backup.fazer_backup(self.banco, self.destino)
        self.post("/itens/1/excluir")
        self.assertEqual(self.titulos(self.banco), ["Watchmen"])
        guardado = self.restaurar.restaurar(caminho, self.banco)
        self.assertEqual(self.titulos(self.banco), ["Duna", "Watchmen"])
        self.assertEqual(self.titulos(guardado), ["Watchmen"])  # o estado anterior fica guardado

    def test_copias_antigas_sao_apagadas_e_as_novas_ficam(self):
        velho = self.backup.fazer_backup(self.banco, self.destino, agora=datetime.now() - timedelta(days=30))
        antigo = time.time() - 30 * 86400
        os.utime(velho, (antigo, antigo))
        novo = self.backup.fazer_backup(self.banco, self.destino, dias=14)
        self.assertFalse(os.path.exists(velho))
        self.assertTrue(os.path.exists(novo))

    def test_restaurar_recusa_copia_que_nao_e_banco(self):
        falso = os.path.join(self.pasta.name, "lixo.db")
        with open(falso, "wb") as arq:
            arq.write(b"isto nao e um banco sqlite" * 50)
        with self.assertRaises(sqlite3.DatabaseError):
            self.restaurar.restaurar(falso, self.banco)
        self.assertEqual(self.titulos(self.banco), ["Duna", "Watchmen"])  # banco intacto

    def test_linha_de_comando_devolve_codigo_de_erro(self):
        self.assertEqual(self.backup.main(["--banco", "/nao/existe.db", "--destino", self.destino]), 1)
        self.assertEqual(self.backup.main(["--banco", self.banco, "--destino", self.destino]), 0)


class ProxyHttpsTeste(unittest.TestCase):
    """Atrás do nginx (PROXY_HOPS=1): esquema, IP e cookie vêm dos cabeçalhos X-Forwarded-*."""

    def criar(self, saltos):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        return create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "chave-de-teste",
                "PROXY_HOPS": saltos,
                "SESSION_COOKIE_SECURE": True,
                "DATABASE": os.path.join(self.pasta.name, "t.db"),
            }
        ).test_client()

    def test_https_pelo_proxy_ativa_hsts_e_cookie_seguro(self):
        cliente = self.criar(1)
        r = cliente.get("/entrar", headers={"X-Forwarded-Proto": "https", "X-Forwarded-For": "10.1.2.3"})
        self.assertIn("max-age=31536000", r.headers.get("Strict-Transport-Security", ""))
        self.assertIn("Secure", r.headers.get("Set-Cookie", ""))
        self.assertIn("HttpOnly", r.headers.get("Set-Cookie", ""))

    def test_sem_https_nao_ha_hsts(self):
        cliente = self.criar(1)
        r = cliente.get("/entrar", headers={"X-Forwarded-Proto": "http"})
        self.assertNotIn("Strict-Transport-Security", r.headers)

    def test_sem_proxy_configurado_o_cabecalho_forjado_e_ignorado(self):
        cliente = self.criar(0)
        r = cliente.get("/entrar", headers={"X-Forwarded-Proto": "https"})
        self.assertNotIn("Strict-Transport-Security", r.headers)
