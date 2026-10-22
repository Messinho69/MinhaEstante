# -*- coding: utf-8 -*-
"""
Modelos de Item e RegistroLeitura.
"""
from datetime import datetime, timezone, date
from models import db


class Item(db.Model):
    """Modelo que representa um item da coleção (HQ, livro ou série)."""

    __tablename__ = 'item'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey('usuario.id', ondelete='CASCADE'),
        nullable=False
    )
    titulo = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(10), nullable=False)  # 'HQ', 'livro', 'série'
    autor = db.Column(db.String(150), nullable=True)
    editora = db.Column(db.String(100), nullable=True)
    sinopse = db.Column(db.Text, nullable=True)
    capa_url = db.Column(db.String(500), nullable=True)
    ano_publicacao = db.Column(db.Integer, nullable=True)
    total_unidades = db.Column(db.Integer, nullable=True)
    data_cadastro = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relacionamentos
    registro = db.relationship(
        'RegistroLeitura',
        backref='item',
        uselist=False,
        cascade='all, delete-orphan'
    )

    # Valores válidos para o campo 'tipo'
    TIPOS_VALIDOS = ['HQ', 'livro', 'série']

    def __repr__(self):
        return f'<Item {self.titulo} ({self.tipo})>'


class RegistroLeitura(db.Model):
    """Modelo que registra o progresso de leitura/consumo de um item."""

    __tablename__ = 'registro_leitura'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    item_id = db.Column(
        db.Integer,
        db.ForeignKey('item.id', ondelete='CASCADE'),
        nullable=False,
        unique=True
    )
    status = db.Column(db.String(15), nullable=False, default='quero_ler')
    progresso_atual = db.Column(db.Integer, nullable=False, default=0)
    nota = db.Column(db.Integer, nullable=True)  # 1-5
    resenha = db.Column(db.Text, nullable=True)  # máx 500 caracteres
    data_inicio = db.Column(db.Date, nullable=True)
    data_conclusao = db.Column(db.Date, nullable=True)

    # Valores válidos para o campo 'status'
    STATUS_VALIDOS = ['quero_ler', 'lendo', 'lido']

    def calcular_porcentagem(self):
        """Calcula a porcentagem concluída com base no total de unidades."""
        if not self.item or not self.item.total_unidades or self.item.total_unidades <= 0:
            return 0
        porcentagem = int((self.progresso_atual / self.item.total_unidades) * 100)
        return min(porcentagem, 100)

    def alterar_status(self, novo_status):
        """
        Altera o status do registro com regras de negócio:
        - Ao mudar para 'lendo': define data_inicio se for nula.
        - Ao mudar para 'lido': define data_conclusao e iguala progresso ao total.
        """
        if novo_status not in self.STATUS_VALIDOS:
            raise ValueError(f'Status inválido: {novo_status}')

        self.status = novo_status

        if novo_status == 'lendo' and self.data_inicio is None:
            self.data_inicio = date.today()

        if novo_status == 'lido':
            self.data_conclusao = date.today()
            if self.item and self.item.total_unidades:
                self.progresso_atual = self.item.total_unidades

    def atualizar_progresso(self, valor):
        """
        Atualiza o progresso atual com validações:
        - Somente permitido quando status='lendo'.
        - Valor deve ser >= 0 e <= total_unidades (quando definido).
        """
        if self.status != 'lendo':
            raise ValueError('Progresso só pode ser atualizado quando o status for "lendo".')

        if valor < 0:
            raise ValueError('O progresso não pode ser negativo.')

        if self.item and self.item.total_unidades is not None:
            if valor > self.item.total_unidades:
                raise ValueError(
                    f'O progresso não pode ser maior que o total ({self.item.total_unidades}).'
                )

        self.progresso_atual = valor

    def definir_nota(self, nota, resenha=None):
        """
        Define a nota (1-5) e uma resenha opcional (máx 500 caracteres).
        """
        if nota is not None:
            if not (1 <= nota <= 5):
                raise ValueError('A nota deve estar entre 1 e 5.')
        self.nota = nota

        if resenha and len(resenha) > 500:
            raise ValueError('A resenha não pode ultrapassar 500 caracteres.')
        self.resenha = resenha

    def __repr__(self):
        return f'<RegistroLeitura item_id={self.item_id} status={self.status}>'
