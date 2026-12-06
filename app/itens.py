"""Itens do acervo: cadastro, edição, exclusão (RF02) e status (RF03)."""

import sqlite3

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from . import leituras
from .auth import login_obrigatorio
from .db import get_db, id_valido

bp = Blueprint("itens", __name__)

TIPOS = ("HQ", "livro", "série")
STATUS = ("quero ler", "lendo", "lido")
# Catálogo em três níveis: obra > fase > publicação (o formato descreve a publicação).
FORMATOS = ("mensal", "encadernado", "republicação", "edição brasileira", "edição original", "mangá", "independente")
# Ordenações do acervo: chave -> (rótulo, trecho fixo de SQL; nunca vem do usuário).
ORDENS = {
    "titulo": ("Título (A-Z)", "minusculas(titulo)"),
    "recentes": ("Adicionados recentemente", "id DESC"),
    "nota": ("Melhor avaliados", "nota IS NULL, nota DESC, minusculas(titulo)"),
    "aleatorio": ("Aleatório", "RANDOM()"),
}
LIMITE_NUMERO = 100000
LIMITE_RESENHA = 500


def buscar_item(item_id):
    """Devolve o item se for do usuário logado; 404 se não existe, 403 se é de outro."""
    if not id_valido(item_id):
        abort(404)
    item = get_db().execute("SELECT * FROM item WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    if item["usuario_id"] != g.usuario["id"]:
        abort(403)
    return item


def inteiro_opcional(texto, rotulo, minimo, maximo=LIMITE_NUMERO):
    """Converte texto em inteiro. Devolve (valor, erro); texto vazio vira (None, None)."""
    texto = (texto or "").strip()
    if not texto:
        return None, None
    try:
        valor = int(texto)
    except ValueError:
        return None, f"{rotulo} deve ser um número inteiro."
    if valor < minimo or valor > maximo:
        return None, f"{rotulo} deve estar entre {minimo} e {maximo}."
    return valor, None


def validar_dados(form, progresso_atual=0):
    """Valida os dados cadastrais de um item. Devolve (dados, erros)."""
    erros = []

    titulo = form.get("titulo", "").strip()
    if not titulo:
        erros.append("Informe o título.")
    elif len(titulo) > 200:
        erros.append("O título pode ter no máximo 200 caracteres.")

    tipo = form.get("tipo", "")
    if tipo not in TIPOS:
        erros.append("Escolha o tipo: HQ, livro ou série.")

    autor = form.get("autor", "").strip() or None
    if autor and len(autor) > 150:
        erros.append("O autor pode ter no máximo 150 caracteres.")

    sinopse = form.get("sinopse", "").strip() or None
    if sinopse and len(sinopse) > 3000:
        erros.append("A sinopse pode ter no máximo 3000 caracteres.")

    capa_url = form.get("capa_url", "").strip() or None
    if capa_url and (len(capa_url) > 255 or not capa_url.startswith("https://")):
        erros.append("O endereço da capa deve começar com https:// (até 255 caracteres).")

    obra = form.get("obra", "").strip() or None
    if obra and len(obra) > 100:
        erros.append("A obra pode ter no máximo 100 caracteres.")
    fase = form.get("fase", "").strip() or None
    if fase and len(fase) > 100:
        erros.append("A fase pode ter no máximo 100 caracteres.")
    if fase and not obra:
        erros.append("Para informar a fase, informe também a obra.")
    editora = form.get("editora", "").strip() or None
    if editora and len(editora) > 100:
        erros.append("A editora pode ter no máximo 100 caracteres.")
    formato = form.get("formato", "").strip() or None
    if formato and formato not in FORMATOS:
        erros.append("Escolha um formato da lista.")

    total, erro = inteiro_opcional(form.get("total"), "O total", 1)
    if erro:
        erros.append(erro)
    elif total is not None and total < progresso_atual:
        erros.append(f"O total não pode ser menor que o progresso atual ({progresso_atual}).")

    dados = {
        "titulo": titulo,
        "tipo": tipo,
        "autor": autor,
        "sinopse": sinopse,
        "capa_url": capa_url,
        "total": total,
        "obra": obra,
        "fase": fase,
        "formato": formato,
        "editora": editora,
    }
    return dados, erros


def descrever_progresso(item):
    """Texto curto como '12 de 40'; vazio quando não há progresso a mostrar."""
    if item["total"]:
        return f"{item['progresso']} de {item['total']}"
    if item["progresso"]:
        return str(item["progresso"])
    return ""


def percentual(item):
    if item["total"]:
        return min(100, round(item["progresso"] * 100 / item["total"]))
    return 0


@bp.app_template_global()
def progresso_texto(item):
    return descrever_progresso(item)


@bp.app_template_global()
def progresso_percentual(item):
    return percentual(item)


@bp.route("/acervo")
@login_obrigatorio
def acervo():
    """Lista o acervo do usuário; RF07: busca por título e filtros combináveis."""
    busca = request.args.get("q", "").strip()
    tipo = request.args.get("tipo", "")
    status = request.args.get("status", "")
    nota = request.args.get("nota", type=int)
    obra = request.args.get("obra", "").strip()
    so_favoritos = request.args.get("favoritos") == "1"
    ordem = request.args.get("ordem", "")
    if ordem not in ORDENS:
        ordem = "titulo"

    condicoes = ["usuario_id = ?"]
    parametros: list[object] = [g.usuario["id"]]
    filtros: dict[str, object] = {"q": busca, "tipo": "", "status": "", "nota": "", "obra": "", "favoritos": ""}

    if busca:
        # Parte do nome, sem diferenciar maiúsculas; % e _ digitados valem como texto comum.
        texto = busca.casefold().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        condicoes.append("minusculas(titulo) LIKE ? ESCAPE '\\'")
        parametros.append(f"%{texto}%")
    if tipo in TIPOS:
        condicoes.append("tipo = ?")
        parametros.append(tipo)
        filtros["tipo"] = tipo
    if status in STATUS:
        condicoes.append("status = ?")
        parametros.append(status)
        filtros["status"] = status
    if nota is not None and 1 <= nota <= 5:
        condicoes.append("nota = ?")
        parametros.append(nota)
        filtros["nota"] = nota

    if obra:
        condicoes.append("obra = ?")
        parametros.append(obra)
        filtros["obra"] = obra
    if so_favoritos:
        condicoes.append("favorito = 1")
        filtros["favoritos"] = "1"

    banco = get_db()
    itens = banco.execute(
        f"SELECT * FROM item WHERE {' AND '.join(condicoes)} ORDER BY {ORDENS[ordem][1]}",
        parametros,
    ).fetchall()
    obras = [
        linha["obra"]
        for linha in banco.execute(
            "SELECT DISTINCT obra FROM item WHERE usuario_id = ? AND obra IS NOT NULL ORDER BY minusculas(obra)",
            (g.usuario["id"],),
        )
    ]
    ha_filtro = any(filtros.values())
    sugestao = None
    if not ha_filtro:
        sugestao = banco.execute(
            "SELECT * FROM item WHERE usuario_id = ? AND status = 'quero ler' ORDER BY RANDOM() LIMIT 1",
            (g.usuario["id"],),
        ).fetchone()
    return render_template(
        "acervo.html",
        itens=itens,
        filtros=filtros,
        ha_filtro=ha_filtro,
        tipos=TIPOS,
        status_opcoes=STATUS,
        obras=obras,
        ordens=ORDENS,
        ordem=ordem,
        sugestao=sugestao,
    )


@bp.route("/obras")
@login_obrigatorio
def obras():
    """Catálogo em três níveis: obra > fase > publicação (itens do usuário)."""
    linhas = (
        get_db()
        .execute(
            "SELECT * FROM item WHERE usuario_id = ? AND obra IS NOT NULL "
            "ORDER BY minusculas(obra), minusculas(COALESCE(fase, '')), minusculas(titulo)",
            (g.usuario["id"],),
        )
        .fetchall()
    )
    agrupadas: dict[str, dict[str, list[sqlite3.Row]]] = {}
    for item in linhas:
        fases = agrupadas.setdefault(item["obra"], {})
        fases.setdefault(item["fase"] or "", []).append(item)
    return render_template("obras.html", obras=agrupadas)


@bp.route("/itens/<int:item_id>/favorito", methods=("POST",))
@login_obrigatorio
def alternar_favorito(item_id):
    item = buscar_item(item_id)
    banco = get_db()
    banco.execute("UPDATE item SET favorito = ? WHERE id = ?", (0 if item["favorito"] else 1, item_id))
    banco.commit()
    return redirect(url_for("itens.detalhe", item_id=item_id))


@bp.route("/itens/novo", methods=("GET", "POST"))
@login_obrigatorio
def novo():
    dados = {"tipo": "livro"}
    erros = []
    if request.method == "POST":
        dados, erros = validar_dados(request.form)
        if not erros:
            banco = get_db()
            cursor = banco.execute(
                "INSERT INTO item (usuario_id, tipo, titulo, autor, sinopse, capa_url, total, "
                "obra, fase, formato, editora) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    g.usuario["id"],
                    dados["tipo"],
                    dados["titulo"],
                    dados["autor"],
                    dados["sinopse"],
                    dados["capa_url"],
                    dados["total"],
                    dados["obra"],
                    dados["fase"],
                    dados["formato"],
                    dados["editora"],
                ),
            )
            banco.commit()
            flash("Item cadastrado.", "ok")
            return redirect(url_for("itens.detalhe", item_id=cursor.lastrowid))
    return (
        render_template("item_form.html", dados=dados, erros=erros, tipos=TIPOS, formatos=FORMATOS),
        400 if erros else 200,
    )


@bp.route("/itens/<int:item_id>")
@login_obrigatorio
def detalhe(item_id):
    item = dict(buscar_item(item_id))
    banco = get_db()
    em_listas = banco.execute(
        "SELECT l.id, l.nome FROM lista l JOIN item_lista il ON il.lista_id = l.id "
        "WHERE il.item_id = ? ORDER BY minusculas(l.nome)",
        (item_id,),
    ).fetchall()
    outras_listas = banco.execute(
        "SELECT id, nome FROM lista WHERE usuario_id = ? "
        "AND id NOT IN (SELECT lista_id FROM item_lista WHERE item_id = ?) "
        "ORDER BY minusculas(nome)",
        (g.usuario["id"], item_id),
    ).fetchall()
    registros = banco.execute(
        "SELECT * FROM leitura WHERE item_id = ? ORDER BY COALESCE(fim, inicio) DESC, id DESC",
        (item_id,),
    ).fetchall()
    return render_template(
        "item_detalhe.html",
        item=item,
        registros=registros,
        hoje=leituras.hoje(),
        status_opcoes=STATUS,
        formatos=FORMATOS,
        em_listas=em_listas,
        outras_listas=outras_listas,
    )


@bp.route("/itens/<int:item_id>/editar", methods=("POST",))
@login_obrigatorio
def editar(item_id):
    item = buscar_item(item_id)
    dados, erros = validar_dados(request.form, progresso_atual=item["progresso"])
    if erros:
        for erro in erros:
            flash(erro, "erro")
        return redirect(url_for("itens.detalhe", item_id=item_id))

    banco = get_db()
    banco.execute(
        "UPDATE item SET titulo = ?, tipo = ?, autor = ?, sinopse = ?, capa_url = ?, total = ?, "
        "obra = ?, fase = ?, formato = ?, editora = ? WHERE id = ?",
        (
            dados["titulo"],
            dados["tipo"],
            dados["autor"],
            dados["sinopse"],
            dados["capa_url"],
            dados["total"],
            dados["obra"],
            dados["fase"],
            dados["formato"],
            dados["editora"],
            item_id,
        ),
    )
    banco.commit()
    flash("Dados atualizados.", "ok")
    return redirect(url_for("itens.detalhe", item_id=item_id))


@bp.route("/itens/<int:item_id>/status", methods=("POST",))
@login_obrigatorio
def definir_status(item_id):
    item = buscar_item(item_id)
    status = request.form.get("status", "")
    if status not in STATUS:
        abort(400)

    banco = get_db()
    if status == "lido" and item["total"]:
        # Quem terminou de ler não fica com progresso incompleto.
        banco.execute("UPDATE item SET status = ?, progresso = total WHERE id = ?", (status, item_id))
    else:
        banco.execute("UPDATE item SET status = ? WHERE id = ?", (status, item_id))
    leituras.sincronizar(banco, item_id, item["status"], status)
    banco.commit()
    return redirect(url_for("itens.detalhe", item_id=item_id))


@bp.route("/itens/<int:item_id>/excluir", methods=("GET", "POST"))
@login_obrigatorio
def excluir(item_id):
    item = buscar_item(item_id)
    if request.method == "POST":
        banco = get_db()
        banco.execute("DELETE FROM item WHERE id = ?", (item_id,))
        banco.commit()
        flash(f"“{item['titulo']}” foi excluído.", "ok")
        return redirect(url_for("itens.acervo"))
    return render_template("item_excluir.html", item=item)


@bp.route("/itens/<int:item_id>/progresso", methods=("POST",))
@login_obrigatorio
def registrar_progresso(item_id):
    """RF04: registra página, edição ou episódio atual."""
    item = buscar_item(item_id)
    valor, erro = inteiro_opcional(request.form.get("progresso"), "O progresso", 0)
    if erro is None and valor is None:
        erro = "Informe o progresso."
    if erro is None and item["total"] and valor > item["total"]:
        erro = f"O progresso não pode ser maior que o total ({item['total']})."
    if erro:
        flash(erro, "erro")
        return redirect(url_for("itens.detalhe", item_id=item_id))

    status = item["status"]
    if item["total"] and valor == item["total"]:
        status = "lido"  # chegou ao fim
    elif status == "lido" and item["total"] and valor < item["total"]:
        status = "lendo"  # voltou atrás depois de terminar
    elif status == "quero ler" and valor > 0:
        status = "lendo"  # começou a ler

    banco = get_db()
    banco.execute("UPDATE item SET progresso = ?, status = ? WHERE id = ?", (valor, status, item_id))
    leituras.sincronizar(banco, item_id, item["status"], status)
    banco.commit()
    flash("Progresso salvo.", "ok")
    return redirect(url_for("itens.detalhe", item_id=item_id))


@bp.route("/itens/<int:item_id>/avaliacao", methods=("POST",))
@login_obrigatorio
def avaliar(item_id):
    """RF05: nota de 1 a 5 e resenha de até 500 caracteres."""
    buscar_item(item_id)
    nota, erro = inteiro_opcional(request.form.get("nota"), "A nota", 1, 5)
    erros = [erro] if erro else []
    resenha = request.form.get("resenha", "").strip() or None
    if resenha and len(resenha) > LIMITE_RESENHA:
        erros.append(f"A resenha pode ter no máximo {LIMITE_RESENHA} caracteres.")
    if erros:
        for e in erros:
            flash(e, "erro")
        return redirect(url_for("itens.detalhe", item_id=item_id))

    banco = get_db()
    banco.execute("UPDATE item SET nota = ?, resenha = ? WHERE id = ?", (nota, resenha, item_id))
    banco.commit()
    flash("Avaliação salva.", "ok")
    return redirect(url_for("itens.detalhe", item_id=item_id))
