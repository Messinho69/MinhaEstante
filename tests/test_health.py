import unittest

from app import create_app


class TestHealthCheck(unittest.TestCase):
    def test_health_check_verifica_aplicacao_e_banco(self):
        app = create_app({"TESTING": True, "DATABASE": ":memory:"})
        resposta = app.test_client().get("/health")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.get_json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
