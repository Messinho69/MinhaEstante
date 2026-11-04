// Busca no catálogo (RF08): lista obras e preenche o formulário de novo item.
// Sem innerHTML: todo texto vindo da API entra por textContent (evita XSS).
(function () {
  "use strict";

  var secao = document.getElementById("busca-catalogo");
  if (!secao) return;
  secao.hidden = false; // sem JavaScript a seção fica escondida e o cadastro manual segue normal

  var campo = document.getElementById("catalogo-termo");
  var botao = document.getElementById("catalogo-buscar");
  var aviso = document.getElementById("catalogo-aviso");
  var lista = document.getElementById("catalogo-resultados");

  function definir(id, valor) {
    var elemento = document.getElementById(id);
    if (elemento) elemento.value = valor || "";
  }

  function preencher(obra) {
    definir("campo-titulo", obra.titulo);
    definir("campo-autor", obra.autor);
    definir("campo-capa", obra.capa_url);
    definir("campo-sinopse", obra.sinopse);
    definir("campo-total", obra.total ? String(obra.total) : "");
    aviso.textContent = "Dados preenchidos. Confira, escolha o tipo e salve.";
    document.getElementById("campo-titulo").focus();
  }

  function criarResultado(obra) {
    var item = document.createElement("li");
    var escolher = document.createElement("button");
    escolher.type = "button";

    if (obra.capa_url) {
      var capa = document.createElement("img");
      capa.src = obra.capa_url;
      capa.alt = "";
      capa.loading = "lazy";
      capa.referrerPolicy = "no-referrer";
      escolher.appendChild(capa);
    }

    var texto = document.createElement("span");
    var titulo = document.createElement("strong");
    titulo.textContent = obra.titulo;
    texto.appendChild(titulo);
    if (obra.autor) {
      texto.appendChild(document.createElement("br"));
      texto.appendChild(document.createTextNode(obra.autor));
    }
    escolher.appendChild(texto);

    escolher.addEventListener("click", function () {
      preencher(obra);
    });
    item.appendChild(escolher);
    return item;
  }

  function buscar() {
    var termo = campo.value.trim();
    lista.textContent = "";
    if (termo.length < 2) {
      aviso.textContent = "Digite pelo menos 2 caracteres.";
      return;
    }

    aviso.textContent = "Buscando…";
    botao.disabled = true;
    var endereco = secao.getAttribute("data-url") + "?q=" + encodeURIComponent(termo);

    fetch(endereco, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (resposta) {
        return resposta
          .json()
          .catch(function () {
            return {};
          })
          .then(function (corpo) {
            return { ok: resposta.ok, corpo: corpo };
          });
      })
      .then(function (retorno) {
        if (!retorno.ok) {
          aviso.textContent =
            retorno.corpo.erro || "Não foi possível buscar agora. Preencha os dados manualmente.";
          return;
        }
        var obras = retorno.corpo.resultados || [];
        if (!obras.length) {
          aviso.textContent = "Nenhuma obra encontrada. Você pode preencher os dados manualmente.";
          return;
        }
        aviso.textContent =
          obras.length + (obras.length === 1 ? " resultado." : " resultados.") +
          " Escolha um para preencher o formulário.";
        obras.forEach(function (obra) {
          lista.appendChild(criarResultado(obra));
        });
      })
      .catch(function () {
        aviso.textContent = "Sem conexão com o catálogo. Preencha os dados manualmente.";
      })
      .then(function () {
        botao.disabled = false;
      });
  }

  botao.addEventListener("click", buscar);
  campo.addEventListener("keydown", function (evento) {
    if (evento.key === "Enter") {
      evento.preventDefault();
      buscar();
    }
  });
})();
