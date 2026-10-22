# -*- coding: utf-8 -*-
"""
Configurações e Fixtures do Pytest para a aplicação Minha Estante.
"""
import pytest
import sys
import os

# Garantir que a raiz da aplicação está no PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from config import Config
from models import db
from models.usuario import Usuario


class TestConfig(Config):
    """Configurações específicas para execução de testes automatizados."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SECRET_KEY = 'chave-teste-qualidade'
    WTF_CSRF_ENABLED = False


@pytest.fixture
def app():
    """Cria e configura uma instância limpa da aplicação para os testes."""
    aplicacao = create_app(TestConfig)

    with aplicacao.app_context():
        db.create_all()
        yield aplicacao
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Cliente de testes Flask para realizar requisições HTTP."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Executor de comandos CLI da aplicação."""
    return app.test_cli_runner()


@pytest.fixture
def usuario_teste(app):
    """Cria um usuário padrão para os testes."""
    with app.app_context():
        usuario = Usuario(nome='Leitor Teste', email='leitor@teste.com')
        usuario.definir_senha('senha1234')
        db.session.add(usuario)
        db.session.commit()
        return usuario.id


@pytest.fixture
def auth_client(client, usuario_teste):
    """Cliente autenticado com a sessão do usuário de teste."""
    client.post('/login', data={
        'email': 'leitor@teste.com',
        'senha': 'senha1234'
    }, follow_redirects=True)
    return client
