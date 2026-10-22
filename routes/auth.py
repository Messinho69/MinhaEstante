# -*- coding: utf-8 -*-
"""
Rotas de autenticação: registro, login e logout.
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db
from models.usuario import Usuario

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    """Página inicial (landing page)."""
    if current_user.is_authenticated:
        return redirect(url_for('itens.colecao'))
    return render_template('index.html')


@auth_bp.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    """Página de registro de novo usuário."""
    if current_user.is_authenticated:
        return redirect(url_for('itens.colecao'))

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '')
        confirmar_senha = request.form.get('confirmar_senha', '')

        # Validações
        erros = []
        if not nome:
            erros.append('O nome é obrigatório.')
        if not email:
            erros.append('O e-mail é obrigatório.')
        if not senha or len(senha) < 8:
            erros.append('A senha deve ter no mínimo 8 caracteres.')
        if senha != confirmar_senha:
            erros.append('As senhas não coincidem.')

        # Verificar se o e-mail já está cadastrado
        if not erros and Usuario.query.filter_by(email=email).first():
            erros.append('Este e-mail já está cadastrado.')

        if erros:
            for erro in erros:
                flash(erro, 'danger')
            return render_template('cadastro.html', nome=nome, email=email)

        # Criar o novo usuário
        novo_usuario = Usuario(nome=nome, email=email)
        novo_usuario.definir_senha(senha)
        db.session.add(novo_usuario)
        db.session.commit()

        flash('Cadastro realizado com sucesso! Faça login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('cadastro.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Página de login."""
    if current_user.is_authenticated:
        return redirect(url_for('itens.colecao'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '')

        usuario = Usuario.query.filter_by(email=email).first()

        if usuario and usuario.verificar_senha(senha):
            login_user(usuario)
            # Redirecionar para a página que o usuário tentou acessar, se houver
            proxima = request.args.get('next')
            flash(f'Bem-vindo(a), {usuario.nome}!', 'success')
            return redirect(proxima or url_for('itens.colecao'))
        else:
            flash('E-mail ou senha inválidos.', 'danger')

    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Encerra a sessão do usuário."""
    logout_user()
    flash('Você saiu da sua conta.', 'info')
    return redirect(url_for('auth.index'))
