# -*- coding: utf-8 -*-
"""
Modelo de Usuário com integração Flask-Login.
"""
from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from models import db


class Usuario(UserMixin, db.Model):
    """Modelo que representa um usuário do sistema."""

    __tablename__ = 'usuario'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    data_cadastro = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relacionamentos
    itens = db.relationship('Item', backref='usuario', lazy='dynamic', cascade='all, delete-orphan')
    listas = db.relationship('Lista', backref='usuario', lazy='dynamic', cascade='all, delete-orphan')

    def definir_senha(self, senha):
        """Gera o hash da senha usando Werkzeug."""
        self.senha_hash = generate_password_hash(senha)

    def verificar_senha(self, senha):
        """Verifica se a senha informada corresponde ao hash armazenado."""
        return check_password_hash(self.senha_hash, senha)

    def __repr__(self):
        return f'<Usuario {self.email}>'
