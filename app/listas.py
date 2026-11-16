"""Listas personalizadas (RF06)."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .auth import login_obrigatorio
from .db import get_db, id_valido
from .perfil import novo_token
from .itens import buscar_item

bp = Blueprint("listas", __name__)

LIMITE_NOME = 80
LIMITE_DESCRICAO = 1000
LIMITE_NOTA = 300
ORDEM_GUIA = "il.posicao, il.rowid"


def buscar_lista(lista_id):
    """Devolve a lista se for do usuário logado; 404 se não existe, 403 se é de outro."""
    if not id_valido(lista_id):
        abort(404)
    lista = get_db().execute("SELECT * FROM lista WHERE id = ?", (lista_id,)).fetchone()
    if lista is None:
        abort(404)
    if lista["usuario_id"] != g.usuario["id"]:
        abort(403)
    return lista


@bp.route("/listas")
@login_obrigatorio
def index():
    banco = get_db()
    listas = banco.execute(
        "SELECT l.id, l.nome, COUNT(il.item_id) AS quantidade "
        "FROM lista l LEFT JOIN item_lista il ON il.lista_id = l.id "
        "WHERE l.usuario_id = ? GROUP BY l.id ORDER BY minusculas(l.nome)",
        (g.usuario["id"],),
    ).fetchall()

    selecionada = None
    lista_id = request.args.get("id", type=int)
    if lista_id is not None:
        selecionada = buscar_lista(lista_id)
    elif listas:
        selecionada = buscar_lista(listas[0]["id"])

    itens = []
    if selecionada is not None:
        itens = banco.execute(
            "SELECT i.*, il.nota AS nota_guia FROM item i JOIN item_lista il ON il.item_id = i.id "
            f"WHERE il.lista_id = ? ORDER BY {ORDEM_GUIA}",
            (selecionada["id"],),
        ).fetchall()
    lidos = sum(1 for i in itens if i["status"] == "lido")
    return render_template(
        "listas.html", listas=listas, selecionada=selecionada, itens=itens, lidos=lidos
    )


@bp.route("/listas/nova", methods=("POST",))
@login_obrigatorio
def nova():
    nome = request.form.get("nome", "").strip()
    banco = get_db()

    erro = None
    if not nome:
        erro = "Informe o nome da lista."
    elif len(nome) > LIMITE_NOME:
        erro = f"O nome pode ter no máximo {LIMITE_NOME} caracteres."
    elif banco.execute(
        "SELECT 1 FROM lista WHERE usuario_id = ? AND minusculas(nome) = ?",
        (g.usuario["id"], nome.casefold()),
    ).fetchone():
        erro = "Você já tem uma lista com esse nome."

    if erro:
        flash(erro, "erro")
        return redirect(url_for("listas.index"))

    cursor = banco.execute(
        "INSERT INTO lista (usuario_id, nome) VALUES (?, ?)", (g.usuario["id"], nome)
    )
    banco.commit()
    flash("Lista criada.", "ok")
    return redirect(url_for("listas.index", id=cursor.lastrowid))


@bp.route("/listas/<int:lista_id>/publica", methods=("POST",))
@login_obrigatorio
def alternar_publica(lista_id):
    """Liga ou desliga o compartilhamento por link. O endereço continua o mesmo ao religar."""
    lista = buscar_lista(lista_id)
    tornar_publica = not lista["publica"]
    banco = get_db()
    banco.execute(
        "UPDATE lista SET publica = ?, token = ? WHERE id = ?",
        (1 if tornar_publica else 0, lista["token"] or novo_token(), lista_id),
    )
    banco.commit()
    flash("Lista pública: qualquer pessoa com o link pode ver." if tornar_publica else "Lista privada.", "ok")
    return redirect(url_for("listas.index", id=lista_id))


@bp.route("/listas/<int:lista_id>/excluir", methods=("GET", "POST"))
@login_obrigatorio
def excluir(lista_id):
    lista = buscar_lista(lista_id)
    if request.method == "POST":
        banco = get_db()
        # Só a lista e suas ligações somem (ON DELETE CASCADE); os itens continuam no acervo.
        banco.execute("DELETE FROM lista WHERE id = ?", (lista_id,))
        banco.commit()
        flash(f"Lista “{lista['nome']}” excluída. Os itens continuam no acervo.", "ok")
        return redirect(url_for("listas.index"))
    return render_template("lista_excluir.html", lista=lista)


@bp.route("/listas/itens/adicionar", methods=("POST",))
@login_obrigatorio
def adicionar_item():
    lista_id = request.form.get("lista_id", type=int)
    item_id = request.form.get("item_id", type=int)
    if lista_id is None or item_id is None:
        abort(400)
    lista = buscar_lista(lista_id)
    item = buscar_item(item_id)  # confirma que o item também é do usuário

    banco = get_db()
    banco.execute(
        "INSERT OR IGNORE INTO item_lista (lista_id, item_id, posicao) VALUES (?, ?, "
        "(SELECT COALESCE(MAX(posicao), 0) + 1 FROM item_lista WHERE lista_id = ?))",
        (lista["id"], item["id"], lista["id"]),
    )
    banco.commit()
    if request.form.get("voltar") == "item":
        return redirect(url_for("itens.detalhe", item_id=item["id"]))
    return redirect(url_for("listas.index", id=lista["id"]))


@bp.route("/listas/<int:lista_id>/itens/<int:item_id>/remover", methods=("POST",))
@login_obrigatorio
def remover_item(lista_id, item_id):
    lista = buscar_lista(lista_id)
    item = buscar_item(item_id)
    banco = get_db()
    banco.execute(
        "DELETE FROM item_lista WHERE lista_id = ? AND item_id = ?", (lista["id"], item["id"])
    )
    banco.commit()
    if request.form.get("voltar") == "item":
        return redirect(url_for("itens.detalhe", item_id=item["id"]))
    return redirect(url_for("listas.index", id=lista["id"]))


@bp.route("/listas/<int:lista_id>/descricao", methods=("POST",))
@login_obrigatorio
def editar_descricao(lista_id):
    """Guia de leitura: texto de apresentação da lista (aparece também na página pública)."""
    lista = buscar_lista(lista_id)
    descricao = request.form.get("descricao", "").strip() or None
    if descricao and len(descricao) > LIMITE_DESCRICAO:
        flash(f"A descrição pode ter no máximo {LIMITE_DESCRICAO} caracteres.", "erro")
    else:
        banco = get_db()
        banco.execute("UPDATE lista SET descricao = ? WHERE id = ?", (descricao, lista["id"]))
        banco.commit()
        flash("Descrição salva.", "ok")
    return redirect(url_for("listas.index", id=lista["id"]))


@bp.route("/listas/<int:lista_id>/itens/<int:item_id>/mover", methods=("POST",))
@login_obrigatorio
def mover_item(lista_id, item_id):
    """Sobe ou desce um item na ordem de leitura da lista."""
    lista = buscar_lista(lista_id)
    item = buscar_item(item_id)
    direcao = request.form.get("direcao")
    if direcao not in ("cima", "baixo"):
        abort(400)
    banco = get_db()
    ids = [
        linha["item_id"]
        for linha in banco.execute(
            f"SELECT il.item_id FROM item_lista il WHERE il.lista_id = ? ORDER BY {ORDEM_GUIA}",
            (lista["id"],),
        )
    ]
    if item["id"] not in ids:
        abort(404)
    i = ids.index(item["id"])
    j = i - 1 if direcao == "cima" else i + 1
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]
    for posicao, outro in enumerate(ids, start=1):  # renumera: também arruma listas antigas
        banco.execute(
            "UPDATE item_lista SET posicao = ? WHERE lista_id = ? AND item_id = ?",
            (posicao, lista["id"], outro),
        )
    banco.commit()
    return redirect(url_for("listas.index", id=lista["id"]))


@bp.route("/listas/<int:lista_id>/itens/<int:item_id>/nota", methods=("POST",))
@login_obrigatorio
def nota_item(lista_id, item_id):
    """Observação do dono sobre o item dentro do guia (ex.: 'leia antes de Crise')."""
    lista = buscar_lista(lista_id)
    item = buscar_item(item_id)
    nota = request.form.get("nota", "").strip() or None
    if nota and len(nota) > LIMITE_NOTA:
        flash(f"A nota pode ter no máximo {LIMITE_NOTA} caracteres.", "erro")
    else:
        banco = get_db()
        banco.execute(
            "UPDATE item_lista SET nota = ? WHERE lista_id = ? AND item_id = ?",
            (nota, lista["id"], item["id"]),
        )
        banco.commit()
    return redirect(url_for("listas.index", id=lista["id"]))
