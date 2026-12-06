"""RF08: busca de obras no catálogo (Google Books) e preenchimento do cadastro."""

import requests

from app.services.catalogo import CatalogoIndisponivel, GoogleBooks
from tests.base import BaseTeste

URL = "https://api.exemplo.test/volumes"


class RespostaFalsa:
    def __init__(self, dados=None, status=200, json_invalido=False):
        self.dados, self.status, self.json_invalido = dados, status, json_invalido

    def raise_for_status(self):
        if self.status >= 400:
            raise requests.HTTPError(f"{self.status} em {URL}?key=SEGREDO")

    def json(self):
        if self.json_invalido:
            raise ValueError("não é JSON")
        return self.dados


class SessaoFalsa:
    def __init__(self, resposta=None, erro=None):
        self.resposta, self.erro, self.chamadas = resposta, erro, []

    def get(self, url, params=None, timeout=None):
        self.chamadas.append({"url": url, "params": params, "timeout": timeout})
        if self.erro:
            raise self.erro
        return self.resposta


class CatalogoFalso:
    """Substitui o Google Books nos testes das rotas."""

    def __init__(self, resultados=None, erro=None):
        self.resultados, self.erro, self.termos = resultados or [], erro, []

    def buscar(self, titulo, limite=10):
        self.termos.append(titulo)
        if self.erro:
            raise self.erro
        return self.resultados


def volume(titulo="Duna", **info):
    return {"volumeInfo": {"title": titulo, **info}}


def servico(dados=None, **opcoes):
    sessao = SessaoFalsa(RespostaFalsa(dados if dados is not None else {"items": []}))
    return GoogleBooks(URL, sessao=sessao, **opcoes), sessao


class TestServicoGoogleBooks(BaseTeste):
    def test_converte_os_campos_para_o_formulario(self):
        catalogo, _ = servico(
            {
                "items": [
                    volume(
                        "Duna",
                        authors=["Frank Herbert", "Outro Autor"],
                        description="<p>Em <b>Arrakis</b>&nbsp;vive<br>o povo&amp;a especiaria.</p>",
                        imageLinks={"thumbnail": "http://books.exemplo.test/capa?id=1"},
                        pageCount=612,
                    )
                ]
            }
        )
        obra = catalogo.buscar("duna")[0]
        self.assertEqual(obra["titulo"], "Duna")
        self.assertEqual(obra["autor"], "Frank Herbert, Outro Autor")
        self.assertEqual(obra["sinopse"], "Em Arrakis vive o povo&a especiaria.")
        self.assertEqual(obra["capa_url"], "https://books.exemplo.test/capa?id=1")
        self.assertEqual(obra["total"], 612)

    def test_campos_ausentes_viram_vazios(self):
        obra = servico({"items": [volume("Sem Dados")]})[0].buscar("sem")[0]
        self.assertEqual(obra, {"titulo": "Sem Dados", "autor": "", "sinopse": "", "capa_url": "", "total": None})

    def test_descarta_resultados_sem_titulo_ou_malformados(self):
        dados = {"items": [volume(""), {"semVolumeInfo": 1}, "texto", None, volume("Valido")]}
        self.assertEqual([o["titulo"] for o in servico(dados)[0].buscar("x")], ["Valido"])

    def test_limita_a_dez_resultados(self):
        catalogo, sessao = servico({"items": [volume(f"Obra {n}") for n in range(15)]})
        self.assertEqual(len(catalogo.buscar("obra", limite=50)), 10)
        self.assertEqual(sessao.chamadas[0]["params"]["maxResults"], 10)

    def test_valores_fora_dos_limites_do_cadastro_sao_ajustados(self):
        obra = servico(
            {
                "items": [
                    volume(
                        "T" * 300,
                        authors=["A" * 300],
                        description="s" * 5000,
                        imageLinks={"thumbnail": "https://x.test/" + "c" * 300},
                        pageCount=0,
                    )
                ]
            }
        )[0].buscar("t")[0]
        self.assertLessEqual(len(obra["titulo"]), 200)
        self.assertLessEqual(len(obra["autor"]), 150)
        self.assertLessEqual(len(obra["sinopse"]), 3000)
        self.assertEqual(obra["capa_url"], "")
        self.assertIsNone(obra["total"])

    def test_termo_vazio_nao_chama_a_api(self):
        catalogo, sessao = servico()
        self.assertEqual(catalogo.buscar("   "), [])
        self.assertEqual(sessao.chamadas, [])

    def test_envia_termo_timeout_e_chave(self):
        catalogo, sessao = servico(timeout=3, chave="minha-chave")
        catalogo.buscar("  duna  ")
        chamada = sessao.chamadas[0]
        self.assertEqual(chamada["url"], URL)
        self.assertEqual(chamada["params"]["q"], "duna")
        self.assertEqual(chamada["params"]["key"], "minha-chave")
        self.assertEqual(chamada["timeout"], 3)

    def test_sem_chave_nao_envia_o_parametro(self):
        catalogo, sessao = servico()
        catalogo.buscar("duna")
        self.assertNotIn("key", sessao.chamadas[0]["params"])

    def test_falhas_viram_catalogo_indisponivel(self):
        casos = {
            "rede": SessaoFalsa(erro=requests.ConnectionError("sem rede")),
            "tempo": SessaoFalsa(erro=requests.Timeout("lento")),
            "http 500": SessaoFalsa(RespostaFalsa(status=500)),
            "json inválido": SessaoFalsa(RespostaFalsa(json_invalido=True)),
            "formato inesperado": SessaoFalsa(RespostaFalsa(dados=["não", "é", "dict"])),
            "items não é lista": SessaoFalsa(RespostaFalsa(dados={"items": "texto"})),
        }
        for nome, sessao in casos.items():
            with self.subTest(nome), self.assertRaises(CatalogoIndisponivel):
                GoogleBooks(URL, sessao=sessao).buscar("duna")

    def test_mensagem_do_erro_nao_vaza_a_url_nem_a_chave(self):
        sessao = SessaoFalsa(RespostaFalsa(status=500))
        with self.assertRaises(CatalogoIndisponivel) as contexto:
            GoogleBooks(URL, chave="SEGREDO", sessao=sessao).buscar("duna")
        self.assertNotIn("SEGREDO", str(contexto.exception))
        self.assertNotIn(URL, str(contexto.exception))


class TestRotaCatalogo(BaseTeste):
    def setUp(self):
        super().setUp()
        self.obras = [
            {
                "titulo": "Duna",
                "autor": "Frank Herbert",
                "sinopse": "Areia.",
                "capa_url": "https://x.test/c.jpg",
                "total": 612,
            }
        ]
        self.catalogo = CatalogoFalso(self.obras)
        self.app.config["CATALOGO"] = self.catalogo

    def buscar(self, termo="duna", client=None):
        return (client or self.client).get("/catalogo/buscar", query_string={"q": termo})

    def test_exige_login_e_responde_json(self):
        resposta = self.buscar()
        self.assertEqual(resposta.status_code, 401)
        self.assertIn("erro", resposta.get_json())
        self.assertEqual(self.catalogo.termos, [])

    def test_devolve_os_resultados(self):
        self.logar()
        resposta = self.buscar("  duna  ")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.get_json(), {"resultados": self.obras})
        self.assertEqual(self.catalogo.termos, ["duna"])

    def test_termo_curto_ou_ausente_e_recusado(self):
        self.logar()
        for termo in ("", " ", "a"):
            with self.subTest(termo=termo):
                self.assertEqual(self.buscar(termo).status_code, 400)
        self.assertEqual(self.catalogo.termos, [])

    def test_termo_muito_longo_e_cortado(self):
        self.logar()
        self.buscar("x" * 500)
        self.assertEqual(len(self.catalogo.termos[0]), 200)

    def test_sem_resultados_devolve_lista_vazia(self):
        self.logar()
        self.app.config["CATALOGO"] = CatalogoFalso([])
        resposta = self.buscar("nada")
        self.assertEqual((resposta.status_code, resposta.get_json()), (200, {"resultados": []}))

    def test_api_indisponivel_avisa_com_503(self):
        self.logar()
        self.app.config["CATALOGO"] = CatalogoFalso(erro=CatalogoIndisponivel("Timeout"))
        resposta = self.buscar()
        self.assertEqual(resposta.status_code, 503)
        self.assertIn("indisponível", resposta.get_json()["erro"])

    def test_cadastro_manual_continua_funcionando_com_api_fora(self):
        self.logar()
        self.app.config["CATALOGO"] = CatalogoFalso(erro=CatalogoIndisponivel("ConnectionError"))
        self.assertEqual(self.buscar().status_code, 503)
        self.criar_item(titulo="Cadastrado à mão")
        self.assertIn("Cadastrado à mão", self.client.get("/acervo").get_data(as_text=True))

    def test_resultado_do_catalogo_passa_na_validacao_do_cadastro(self):
        """O que o serviço devolve é aceito, sem ajustes, pelo formulário de novo item."""
        self.logar()
        catalogo, _ = servico(
            {
                "items": [
                    volume(
                        "Duna",
                        authors=["Frank Herbert"],
                        description="<p>Areia.</p>",
                        imageLinks={"thumbnail": "http://books.exemplo.test/c.jpg"},
                        pageCount=612,
                    )
                ]
            }
        )
        obra = catalogo.buscar("duna")[0]
        item_id = self.criar_item(**{**obra, "total": str(obra["total"]), "tipo": "livro"})
        item = self.consulta("SELECT * FROM item WHERE id = ?", (item_id,))[0]
        self.assertEqual(
            (item["titulo"], item["autor"], item["capa_url"], item["total"]),
            ("Duna", "Frank Herbert", "https://books.exemplo.test/c.jpg", 612),
        )

    def test_so_a_tela_de_novo_item_tem_a_busca(self):
        self.logar()
        novo = self.client.get("/itens/novo").get_data(as_text=True)
        self.assertIn('id="busca-catalogo"', novo)
        self.assertIn("catalogo.js", novo)
        item_id = self.criar_item()
        detalhe = self.client.get(f"/itens/{item_id}").get_data(as_text=True)
        self.assertNotIn("busca-catalogo", detalhe)
