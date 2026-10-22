# -*- coding: utf-8 -*-
"""
Modelos de Lista e ItemLista.
"""
from datetime import datetime, timezone
from models import db


class ItemLista(db.Model):
    """Modelo associativo entre Item e Lista (many-to-many)."""

    __tablename__ = 'item_lista'

    lista_id = db.Column(
        db.Integer,
        db.ForeignKey('lista.id', ondelete='CASCADE'),
        primary_key=True
    )
    item_id = db.Column(
        db.Integer,
        db.ForeignKey('item.id', ondelete='CASCADE'),
        primary_key=True
    )
    data_adicao = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<ItemLista lista_id={self.lista_id} item_id={self.item_id}>'


class Lista(db.Model):
    """Modelo que representa uma lista personalizada do usuário."""

    __tablename__ = 'lista'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey('usuario.id', ondelete='CASCADE'),
        nullable=False
    )
    nome = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    data_criacao = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relacionamento many-to-many direto com Item
    itens = db.relationship(
        'Item',
        secondary='item_lista',
        backref=db.backref('listas_pertencentes', lazy='dynamic'),
        lazy='dynamic'
    )

    def adicionar_item(self, item):
        """Adiciona um item à lista se já não estiver nela."""
        if not self.possui_item(item):
            self.itens.append(item)

    def remover_item(self, item):
        """Remove um item da lista se estiver nela."""
        if self.possui_item(item):
            self.itens.remove(item)

    def possui_item(self, item):
        """Verifica se o item já está na lista."""
        return self.itens.filter(ItemLista.item_id == item.id).count() > 0

    def __repr__(self):
        return f'<Lista {self.nome}>'
