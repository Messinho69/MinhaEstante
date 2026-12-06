// Busca no catálogo (RF08): lista obras e preenche o formulário de novo item.
// Sem innerHTML: todo texto vindo da API entra por textContent (evita XSS).

/**
 * Obra devolvida pelo catálogo (Google Books), já validada pelo servidor.
 * @typedef {object} Obra
 * @property {string} titulo
 * @property {string} autor
 * @property {string} capa_url
 * @property {string} sinopse
 * @property {number | null} total
 */

/**
 * Busca um elemento obrigatório da página já tipado.
 * @template {HTMLElement} T
 * @param {string} id
 * @param {new () => T} tipo
 * @returns {T}
 */
function elemento(id, tipo) {
  const encontrado = document.getElementById(id);
  if (!(encontrado instanceof tipo)) {
    throw new Error(`Elemento #${id} não encontrado`);
  }
  return encontrado;
}

(function () {
  "use strict";

  const secao = document.getElementById("busca-catalogo");
  if (!secao) return;
  secao.hidden = false; // sem JavaScript a seção fica escondida e o cadastro manual segue normal

  const campo = elemento("catalogo-termo", HTMLInputElement);
  const botao = elemento("catalogo-buscar", HTMLButtonElement);
  const aviso = elemento("catalogo-aviso", HTMLElement);
  const lista = elemento("catalogo-resultados", HTMLUListElement);

  /**
   * @param {string} id
   * @param {string | number | null | undefined} valor
   */
  function definir(id, valor) {
    const alvo = document.getElementById(id);
    if (alvo instanceof HTMLInputElement || alvo instanceof HTMLTextAreaElement) {
      alvo.value = valor ? String(valor) : "";
    }
  }

  /** @param {Obra} obra */
  function preencher(obra) {
    definir("campo-titulo", obra.titulo);
    definir("campo-autor", obra.autor);
    definir("campo-capa", obra.capa_url);
    definir("campo-sinopse", obra.sinopse);
    definir("campo-total", obra.total);
    aviso.textContent = "Dados preenchidos. Confira, escolha o tipo e salve.";
    elemento("campo-titulo", HTMLInputElement).focus();
  }

  /**
   * @param {Obra} obra
   * @returns {HTMLLIElement}
   */
  function criarResultado(obra) {
    const item = document.createElement("li");
    const escolher = document.createElement("button");
    escolher.type = "button";

    if (obra.capa_url) {
      const capa = document.createElement("img");
      capa.src = obra.capa_url;
      capa.alt = "";
      capa.loading = "lazy";
      capa.referrerPolicy = "no-referrer";
      escolher.appendChild(capa);
    }

    const texto = document.createElement("span");
    const titulo = document.createElement("strong");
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
    const termo = campo.value.trim();
    lista.textContent = "";
    if (termo.length < 2) {
      aviso.textContent = "Digite pelo menos 2 caracteres.";
      return;
    }

    aviso.textContent = "Buscando…";
    botao.disabled = true;
    const base = secao?.getAttribute("data-url") || "";
    const endereco = base + "?q=" + encodeURIComponent(termo);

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
        /** @type {Obra[]} */
        const obras = retorno.corpo.resultados || [];
        if (!obras.length) {
          aviso.textContent = "Nenhuma obra encontrada. Você pode preencher os dados manualmente.";
          return;
        }
        aviso.textContent =
          obras.length +
          (obras.length === 1 ? " resultado." : " resultados.") +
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
