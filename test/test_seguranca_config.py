"""Checklist de segurança: segredos, modo debug e cookie de sessão (itens 1, 2, 3 e 11)."""

import os
import re
import subprocess
import sys
import unittest

from app import create_app

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ler(*caminho):
    with open(os.path.join(RAIZ, *caminho), encoding="utf-8") as arquivo:
        return arquivo.read()


def app_de_producao(**config):
    base = {"APP_ENV": "production", "TESTING": False, "DATABASE": ":memory:"}
    base.update(config)
    return create_app(base)


class TestChaveSecreta(unittest.TestCase):
    def test_producao_sem_chave_nao_sobe(self):
        with self.assertRaises(RuntimeError) as contexto:
            app_de_producao(SECRET_KEY=None)
        self.assertIn("SECRET_KEY", str(contexto.exception))

    def test_producao_recusa_a_chave_de_desenvolvimento(self):
        with self.assertRaises(RuntimeError):
            app_de_producao(SECRET_KEY="chave-apenas-para-desenvolvimento")

    def test_producao_recusa_chave_curta(self):
        with self.assertRaises(RuntimeError):
            app_de_producao(SECRET_KEY="abc123")

    def test_producao_aceita_chave_forte(self):
        app = app_de_producao(SECRET_KEY="a" * 32)
        self.assertEqual(app.config["SECRET_KEY"], "a" * 32)

    def test_desenvolvimento_local_usa_chave_padrao(self):
        app = create_app({"APP_ENV": "development", "SECRET_KEY": None, "DATABASE": ":memory:"})
        self.assertTrue(app.config["SECRET_KEY"])


class TestModoDebug(unittest.TestCase):
    def test_debug_vem_desligado(self):
        self.assertFalse(app_de_producao(SECRET_KEY="a" * 32).debug)

    def test_run_py_nao_liga_o_debug_por_padrao(self):
        self.assertNotIn("debug=True", ler("run.py"))

    def test_import_do_run_py_em_producao_exige_a_chave(self):
        """gunicorn importa run:app; sem SECRET_KEY o processo deve falhar já na subida."""
        ambiente = {k: v for k, v in os.environ.items() if k not in ("SECRET_KEY", "APP_ENV")}
        resultado = subprocess.run(
            [sys.executable, "-c", "import run"],
            cwd=RAIZ,
            env=ambiente,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("SECRET_KEY", resultado.stderr)


class TestCookieDeSessao(unittest.TestCase):
    def test_cookie_producao_e_httponly_secure_e_samesite(self):
        app = app_de_producao(SECRET_KEY="a" * 32)
        self.assertTrue(app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertTrue(app.config["SESSION_COOKIE_SECURE"])
        self.assertEqual(app.config["SESSION_COOKIE_SAMESITE"], "Lax")


class TestSegredosNoRepositorio(unittest.TestCase):
    PADROES = re.compile(
        r"AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}"
        r"|BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|AKIA[0-9A-Z]{16}"
    )

    def test_codigo_nao_tem_chave_conhecida(self):
        for pasta, _, arquivos in os.walk(os.path.join(RAIZ, "app")):
            for nome in arquivos:
                if nome.endswith((".py", ".html", ".js", ".css", ".sql")):
                    with open(os.path.join(pasta, nome), encoding="utf-8") as arquivo:
                        texto = arquivo.read()
                    self.assertIsNone(self.PADROES.search(texto), f"possível segredo em {nome}")

    def test_gitignore_cobre_env_e_bancos(self):
        linhas = ler(".gitignore").split()
        for padrao in (".env", "*.db", "instance/"):
            self.assertIn(padrao, linhas)


if __name__ == "__main__":
    unittest.main()
