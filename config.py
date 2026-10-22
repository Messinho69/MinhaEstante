# -*- coding: utf-8 -*-
"""
Configurações da aplicação Minha Estante.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Diretório base do projeto
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Classe de configuração principal."""

    # Chave secreta para sessões e CSRF
    SECRET_KEY = os.environ.get('SECRET_KEY', 'chave-secreta-padrao-trocar-em-producao')

    # Banco de dados SQLite
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'minha_estante.db')
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Google Books API
    GOOGLE_BOOKS_API_URL = 'https://www.googleapis.com/books/v1/volumes'
    GOOGLE_BOOKS_API_KEY = os.environ.get('GOOGLE_BOOKS_API_KEY', '')
