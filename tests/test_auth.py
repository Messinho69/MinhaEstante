# -*- coding: utf-8 -*-
"""
Testes automatizados do módulo de Autenticação (RF01, RNF01).
Casos de Teste: CT01 a CT06.
"""
from models.usuario import Usuario


def test_ct01_cadastro_valido(client, app):
    """CT01: Cadastro de usuário com dados válidos e integridade do hash."""
    resposta = client.post('/cadastro', data={
        'nome': 'Peter Parker',
        'email': 'peter@dailybugle.com',
        'senha': 'comgrandespoderes',
        'confirmar_senha': 'comgrandespoderes'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert b'Cadastro realizado com sucesso' in resposta.data

    with app.app_context():
        usuario = Usuario.query.filter_by(email='peter@dailybugle.com').first()
        assert usuario is not None
        assert usuario.nome == 'Peter Parker'
        # RNF01: Senha nunca deve ser armazenada em texto puro
        assert usuario.senha_hash != 'comgrandespoderes'
        assert usuario.verificar_senha('comgrandespoderes') is True


def test_ct02_cadastro_email_duplicado(client, usuario_teste):
    """CT02: Tentativa de cadastro com e-mail já existente no sistema."""
    resposta = client.post('/cadastro', data={
        'nome': 'Outro Usuário',
        'email': 'leitor@teste.com',
        'senha': 'senha123456',
        'confirmar_senha': 'senha123456'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'Este e-mail já está cadastrado'.encode('utf-8') in resposta.data


def test_ct03_cadastro_senha_curta(client):
    """CT03: Tentativa de cadastro com senha menor que 8 caracteres."""
    resposta = client.post('/cadastro', data={
        'nome': 'Tony Stark',
        'email': 'tony@stark.com',
        'senha': '12345',
        'confirmar_senha': '12345'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'A senha deve ter no mínimo 8 caracteres'.encode('utf-8') in resposta.data


def test_ct04_login_valido(client, usuario_teste):
    """CT04: Login com credenciais válidas."""
    resposta = client.post('/login', data={
        'email': 'leitor@teste.com',
        'senha': 'senha1234'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'Minha Coleção'.encode('utf-8') in resposta.data


def test_ct05_login_invalido(client, usuario_teste):
    """CT05: Login com senha incorreta (mensagem neutra sem vazamento de dados)."""
    resposta = client.post('/login', data={
        'email': 'leitor@teste.com',
        'senha': 'senha_errada'
    }, follow_redirects=True)

    assert resposta.status_code == 200
    assert 'E-mail ou senha inválidos'.encode('utf-8') in resposta.data


def test_ct06_logout(auth_client):
    """CT06: Encerramento de sessão do usuário."""
    resposta = auth_client.get('/logout', follow_redirects=True)
    assert resposta.status_code == 200
    assert 'Você saiu da sua conta'.encode('utf-8') in resposta.data
