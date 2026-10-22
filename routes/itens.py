# -*- coding: utf-8 -*-
"""
Rotas para CRUD de itens, status, progresso e avaliação.
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import db
from models.item import Item, RegistroLeitura

itens_bp = Blueprint('itens', __name__)


@itens_bp.route('/colecao')
@login_required
def colecao():
    """Dashboard da coleção do usuário com busca e filtros."""
    # Parâmetros de busca e filtro
    busca = request.args.get('busca', '').strip()
    tipo_filtro = request.args.get('tipo', '')
    status_filtro = request.args.get('status', '')
    nota_filtro = request.args.get('nota', '')

    # Query base: apenas itens do usuário autenticado
    query = Item.query.filter_by(usuario_id=current_user.id)

    # Busca por título (LIKE)
    if busca:
        query = query.filter(Item.titulo.ilike(f'%{busca}%'))

    # Filtro por tipo
    if tipo_filtro and tipo_filtro in Item.TIPOS_VALIDOS:
        query = query.filter_by(tipo=tipo_filtro)

    # Filtro por status (precisa de join com RegistroLeitura)
    if status_filtro and status_filtro in RegistroLeitura.STATUS_VALIDOS:
        query = query.join(RegistroLeitura).filter(RegistroLeitura.status == status_filtro)

    # Filtro por nota
    if nota_filtro:
        try:
            nota_val = int(nota_filtro)
            if 1 <= nota_val <= 5:
                # Garantir join caso não tenha sido feito acima
                if not status_filtro:
                    query = query.join(RegistroLeitura)
                query = query.filter(RegistroLeitura.nota == nota_val)
        except ValueError:
            pass

    itens = query.order_by(Item.data_cadastro.desc()).all()

    return render_template(
        'colecao.html',
        itens=itens,
        busca=busca,
        tipo_filtro=tipo_filtro,
        status_filtro=status_filtro,
        nota_filtro=nota_filtro
    )


@itens_bp.route('/item/novo', methods=['GET', 'POST'])
@login_required
def novo_item():
    """Formulário para criar um novo item na coleção."""
    if request.method == 'POST':
        titulo = request.form.get('titulo', '').strip()
        tipo = request.form.get('tipo', '').strip()
        autor = request.form.get('autor', '').strip() or None
        editora = request.form.get('editora', '').strip() or None
        sinopse = request.form.get('sinopse', '').strip() or None
        capa_url = request.form.get('capa_url', '').strip() or None
        ano_publicacao = request.form.get('ano_publicacao', '').strip()
        total_unidades = request.form.get('total_unidades', '').strip()

        # Validações
        erros = []
        if not titulo:
            erros.append('O título é obrigatório.')
        if tipo not in Item.TIPOS_VALIDOS:
            erros.append('Tipo inválido. Escolha entre HQ, livro ou série.')

        # Converter campos numéricos
        ano_pub = None
        if ano_publicacao:
            try:
                ano_pub = int(ano_publicacao)
            except ValueError:
                erros.append('Ano de publicação inválido.')

        total_uni = None
        if total_unidades:
            try:
                total_uni = int(total_unidades)
                if total_uni < 0:
                    erros.append('O total de unidades não pode ser negativo.')
            except ValueError:
                erros.append('Total de unidades inválido.')

        if erros:
            for erro in erros:
                flash(erro, 'danger')
            return render_template(
                'novo_item.html',
                titulo=titulo, tipo=tipo, autor=autor, editora=editora,
                sinopse=sinopse, capa_url=capa_url,
                ano_publicacao=ano_publicacao, total_unidades=total_unidades
            )

        # Criar item
        item = Item(
            usuario_id=current_user.id,
            titulo=titulo,
            tipo=tipo,
            autor=autor,
            editora=editora,
            sinopse=sinopse,
            capa_url=capa_url,
            ano_publicacao=ano_pub,
            total_unidades=total_uni
        )
        db.session.add(item)
        db.session.flush()  # Obter o ID do item antes de criar o registro

        # Criar registro de leitura automaticamente com status 'quero_ler'
        registro = RegistroLeitura(item_id=item.id)
        db.session.add(registro)
        db.session.commit()

        flash(f'"{titulo}" adicionado à sua coleção!', 'success')
        return redirect(url_for('itens.colecao'))

    return render_template('novo_item.html')


@itens_bp.route('/item/<int:item_id>')
@login_required
def detalhes(item_id):
    """Página de detalhes de um item."""
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first_or_404()

    # Buscar listas do usuário para o modal de adicionar a listas
    from models.lista import Lista, ItemLista
    listas = Lista.query.filter_by(usuario_id=current_user.id).all()

    # Identificar em quais listas o item já está
    listas_do_item = [
        il.lista_id for il in ItemLista.query.filter_by(item_id=item.id).all()
    ]

    return render_template(
        'detalhes.html',
        item=item,
        listas=listas,
        listas_do_item=listas_do_item
    )


@itens_bp.route('/item/<int:item_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_item(item_id):
    """Formulário para editar um item existente."""
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first_or_404()

    if request.method == 'POST':
        titulo = request.form.get('titulo', '').strip()
        tipo = request.form.get('tipo', '').strip()
        autor = request.form.get('autor', '').strip() or None
        editora = request.form.get('editora', '').strip() or None
        sinopse = request.form.get('sinopse', '').strip() or None
        capa_url = request.form.get('capa_url', '').strip() or None
        ano_publicacao = request.form.get('ano_publicacao', '').strip()
        total_unidades = request.form.get('total_unidades', '').strip()

        erros = []
        if not titulo:
            erros.append('O título é obrigatório.')
        if tipo not in Item.TIPOS_VALIDOS:
            erros.append('Tipo inválido.')

        ano_pub = None
        if ano_publicacao:
            try:
                ano_pub = int(ano_publicacao)
            except ValueError:
                erros.append('Ano de publicação inválido.')

        total_uni = None
        if total_unidades:
            try:
                total_uni = int(total_unidades)
                if total_uni < 0:
                    erros.append('O total de unidades não pode ser negativo.')
            except ValueError:
                erros.append('Total de unidades inválido.')

        if erros:
            for erro in erros:
                flash(erro, 'danger')
            return render_template('editar_item.html', item=item)

        # Atualizar dados do item
        item.titulo = titulo
        item.tipo = tipo
        item.autor = autor
        item.editora = editora
        item.sinopse = sinopse
        item.capa_url = capa_url
        item.ano_publicacao = ano_pub
        item.total_unidades = total_uni
        db.session.commit()

        flash(f'"{titulo}" atualizado com sucesso!', 'success')
        return redirect(url_for('itens.detalhes', item_id=item.id))

    return render_template('editar_item.html', item=item)


@itens_bp.route('/item/<int:item_id>/excluir', methods=['POST'])
@login_required
def excluir_item(item_id):
    """Exclui um item da coleção."""
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first_or_404()
    titulo = item.titulo
    db.session.delete(item)
    db.session.commit()
    flash(f'"{titulo}" removido da coleção.', 'info')
    return redirect(url_for('itens.colecao'))


@itens_bp.route('/item/<int:item_id>/status', methods=['POST'])
@login_required
def alterar_status(item_id):
    """Altera o status de leitura de um item."""
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first_or_404()
    novo_status = request.form.get('status', '')

    if not item.registro:
        flash('Registro de leitura não encontrado.', 'danger')
        return redirect(url_for('itens.detalhes', item_id=item.id))

    try:
        item.registro.alterar_status(novo_status)
        db.session.commit()
        flash(f'Status atualizado para "{novo_status}".', 'success')
    except ValueError as e:
        flash(str(e), 'danger')

    return redirect(url_for('itens.detalhes', item_id=item.id))


@itens_bp.route('/item/<int:item_id>/progresso', methods=['POST'])
@login_required
def atualizar_progresso(item_id):
    """Atualiza o progresso de leitura de um item."""
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first_or_404()

    if not item.registro:
        flash('Registro de leitura não encontrado.', 'danger')
        return redirect(url_for('itens.detalhes', item_id=item.id))

    progresso_str = request.form.get('progresso', '0')
    try:
        progresso = int(progresso_str)
        item.registro.atualizar_progresso(progresso)
        db.session.commit()
        flash('Progresso atualizado!', 'success')
    except ValueError as e:
        flash(str(e), 'danger')

    return redirect(url_for('itens.detalhes', item_id=item.id))


@itens_bp.route('/item/<int:item_id>/avaliar', methods=['POST'])
@login_required
def avaliar_item(item_id):
    """Define nota e resenha de um item."""
    item = Item.query.filter_by(id=item_id, usuario_id=current_user.id).first_or_404()

    if not item.registro:
        flash('Registro de leitura não encontrado.', 'danger')
        return redirect(url_for('itens.detalhes', item_id=item.id))

    nota_str = request.form.get('nota', '')
    resenha = request.form.get('resenha', '').strip() or None

    try:
        nota = int(nota_str) if nota_str else None
        item.registro.definir_nota(nota, resenha)
        db.session.commit()
        flash('Avaliação salva!', 'success')
    except ValueError as e:
        flash(str(e), 'danger')

    return redirect(url_for('itens.detalhes', item_id=item.id))
