# -*- coding: utf-8 -*-
"""
Rotas para CRUD de listas personalizadas.
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db
from models.lista import Lista, ItemLista
from models.item import Item

listas_bp = Blueprint('listas', __name__)


@listas_bp.route('/listas')
@login_required
def listar():
    """Exibe todas as listas do usuário."""
    listas = Lista.query.filter_by(usuario_id=current_user.id).order_by(Lista.data_criacao.desc()).all()
    return render_template('listas.html', listas=listas)


@listas_bp.route('/listas/nova', methods=['POST'])
@login_required
def criar_lista():
    """Cria uma nova lista."""
    nome = request.form.get('nome', '').strip()
    descricao = request.form.get('descricao', '').strip() or None

    if not nome:
        flash('O nome da lista é obrigatório.', 'danger')
        return redirect(url_for('listas.listar'))

    lista = Lista(
        usuario_id=current_user.id,
        nome=nome,
        descricao=descricao
    )
    db.session.add(lista)
    db.session.commit()
    flash(f'Lista "{nome}" criada com sucesso!', 'success')
    return redirect(url_for('listas.listar'))


@listas_bp.route('/listas/<int:lista_id>/editar', methods=['POST'])
@login_required
def editar_lista(lista_id):
    """Edita o nome e descrição de uma lista."""
    lista = Lista.query.filter_by(id=lista_id, usuario_id=current_user.id).first_or_404()

    nome = request.form.get('nome', '').strip()
    descricao = request.form.get('descricao', '').strip() or None

    if not nome:
        flash('O nome da lista é obrigatório.', 'danger')
        return redirect(url_for('listas.listar'))

    lista.nome = nome
    lista.descricao = descricao
    db.session.commit()
    flash(f'Lista "{nome}" atualizada!', 'success')
    return redirect(url_for('listas.listar'))


@listas_bp.route('/listas/<int:lista_id>/excluir', methods=['POST'])
@login_required
def excluir_lista(lista_id):
    """Exclui uma lista."""
    lista = Lista.query.filter_by(id=lista_id, usuario_id=current_user.id).first_or_404()
    nome = lista.nome
    db.session.delete(lista)
    db.session.commit()
    flash(f'Lista "{nome}" excluída.', 'info')
    return redirect(url_for('listas.listar'))


@listas_bp.route('/listas/<int:lista_id>/adicionar', methods=['POST'])
@login_required
def adicionar_item(lista_id):
    """Adiciona um item a uma lista."""
    lista = Lista.query.filter_by(id=lista_id, usuario_id=current_user.id).first_or_404()
    item_id = request.form.get('item_id', type=int)

    if not item_id:
        flash('Item inválido.', 'danger')
        return redirect(url_for('listas.listar'))

    # Verificar se o item pertence ao usuário
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first()
    if not item:
        flash('Item não encontrado.', 'danger')
        return redirect(url_for('listas.listar'))

    # Verificar duplicata
    if lista.possui_item(item):
        flash(f'"{item.titulo}" já está na lista "{lista.nome}".', 'warning')
    else:
        lista.adicionar_item(item)
        db.session.commit()
        flash(f'"{item.titulo}" adicionado à lista "{lista.nome}"!', 'success')

    referrer = request.form.get('redirect_to', '')
    if referrer:
        return redirect(referrer)
    return redirect(url_for('listas.listar'))


@listas_bp.route('/listas/<int:lista_id>/remover/<int:item_id>', methods=['POST'])
@login_required
def remover_item(lista_id, item_id):
    """Remove um item de uma lista."""
    lista = Lista.query.filter_by(id=lista_id, usuario_id=current_user.id).first_or_404()
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first()

    if item and lista.possui_item(item):
        lista.remover_item(item)
        db.session.commit()
        flash('Item removido da lista.', 'info')
    else:
        flash('Item não encontrado na lista.', 'warning')

    return redirect(url_for('listas.listar'))
