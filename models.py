import os
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.sql import func
from sqlalchemy.orm import foreign

db = SQLAlchemy()

# --- TABELA DE AVALIAÇÕES ---
class Avaliacoes(db.Model):
    __tablename__ = 'Avaliacoes'
    id_avaliacao = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('Usuarios.id_usuario'), nullable=False)
    tipo = db.Column(db.String(10), nullable=False) # 'filme' ou 'serie'
    id_referencia = db.Column(db.Integer, nullable=False) # ID do filme ou serie
    
    # (MUDANÇA AQUI!) De db.Integer para db.Numeric(4, 1)
    nota = db.Column(db.Numeric(4, 1), nullable=False)
    
    data_avaliacao = db.Column(db.DateTime(timezone=True), server_default=func.now())

# --- TABELA DE FAVORITOS ---
class Favoritos(db.Model):
    __tablename__ = 'Favoritos'
    id_favorito = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('Usuarios.id_usuario'), nullable=False)
    tipo = db.Column(db.String(10), nullable=False)
    id_referencia = db.Column(db.Integer, nullable=False)
    data_favoritado = db.Column(db.DateTime(timezone=True), server_default=func.now())

# --- TABELA ASSISTIR DEPOIS ---
class WatchLater(db.Model):
    __tablename__ = 'WatchLater'
    id_watch_later = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('Usuarios.id_usuario'), nullable=False)
    tipo = db.Column(db.String(10), nullable=False)
    id_referencia = db.Column(db.Integer, nullable=False)
    data_adicionado = db.Column(db.DateTime(timezone=True), server_default=func.now())

# --- TABELA DE SOLICITAÇÃO DE SENHA ---
class PasswordResetRequests(db.Model):
    __tablename__ = 'PasswordResetRequests'
    id_request = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('Usuarios.id_usuario'), nullable=False)
    username = db.Column(db.String(80), nullable=False)
    justification_text = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pendente')
    data_solicitacao = db.Column(db.DateTime(timezone=True), server_default=func.now())
    generated_temp_password = db.Column(db.String(100), nullable=True)


# --- TABELA DE USUÁRIOS ---
class User(db.Model, UserMixin):
    __tablename__ = 'Usuarios'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, unique=True)
    nome = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha_hash = db.Column(db.String(200), nullable=False)
    tipo_usuario = db.Column(db.String(10), nullable=False, default='usuario')
    
    # Relações
    comentarios_feitos = db.relationship('Comentario', backref='autor', lazy=True)
    avaliacoes_feitas = db.relationship('Avaliacoes', backref='autor', lazy=True)
    favoritos = db.relationship('Favoritos', backref='autor', lazy=True, cascade="all, delete-orphan")
    watch_later_list = db.relationship('WatchLater', backref='user', lazy=True, cascade="all, delete-orphan")
    password_requests = db.relationship('PasswordResetRequests', backref='user', lazy=True, cascade="all, delete-orphan")
    recomendacoes_feitas = db.relationship('Recomendacoes', backref='autor', lazy=True, cascade="all, delete-orphan")
    
    def get_id(self):
        return str(self.id_usuario)

    def __init__(self, **kwargs):
        senha = kwargs.pop('senha', None)
        super(User, self).__init__(**kwargs)
        if self.id:
            self.id_usuario = self.id
        if senha:
            self.set_password(senha)

    def set_password(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def check_password(self, senha):
        return check_password_hash(self.senha_hash, senha)


# --- TABELA DE FILMES ---
class Filme(db.Model):
    __tablename__ = 'Filmes'
    id_filme = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.String(400), nullable=False)
    categoria = db.Column(db.String(60), nullable=False)
    bilheteria = db.Column(db.Numeric(15, 2), nullable=True)
    url_trailer = db.Column(db.String(300), nullable=True)
    url_recomendacao = db.Column(db.String(300), nullable=True)
    url_poster = db.Column(db.String(300), nullable=True) 

    comentarios = db.relationship('Comentario', 
                                  primaryjoin="and_(Comentario.tipo=='filme', foreign(Comentario.id_referencia)==Filme.id_filme, Comentario.parent_id==None)", 
                                  lazy='dynamic')
    
    avaliacoes = db.relationship('Avaliacoes', 
                                 primaryjoin="and_(Avaliacoes.tipo=='filme', foreign(Avaliacoes.id_referencia)==Filme.id_filme)", 
                                 lazy='dynamic')
    
    @property
    def avaliacao_media(self):
        notas = [a.nota for a in self.avaliacoes.all()]
        if not notas:
            return 0
        # O round(float(sum(notas) ...)) garante que o cálculo funcione com os novos Decimais/Numerics
        return round(float(sum(notas)) / len(notas), 1)


# --- TABELA DE SÉRIES ---
class Serie(db.Model):
    __tablename__ = 'Series'
    id_serie = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.String(400), nullable=False)
    categoria = db.Column(db.String(60), nullable=False)
    streaming = db.Column(db.String(60), nullable=False)
    url_trailer = db.Column(db.String(300), nullable=True)
    url_recomendacao = db.Column(db.String(300), nullable=True)
    url_poster = db.Column(db.String(300), nullable=True)

    comentarios = db.relationship('Comentario', 
                                  primaryjoin="and_(Comentario.tipo=='serie', foreign(Comentario.id_referencia)==Serie.id_serie, Comentario.parent_id==None)", 
                                  lazy='dynamic',
                                  overlaps="comentarios")

    avaliacoes = db.relationship('Avaliacoes', 
                                 primaryjoin="and_(Avaliacoes.tipo=='serie', foreign(Avaliacoes.id_referencia)==Serie.id_serie)", 
                                 lazy='dynamic',
                                 overlaps="avaliacoes")

    @property
    def avaliacao_media(self):
        notas = [a.nota for a in self.avaliacoes.all()]
        if not notas:
            return 0
        return round(float(sum(notas)) / len(notas), 1)


# --- TABELA DE COMENTÁRIOS ---
class Comentario(db.Model):
    __tablename__ = 'Comentarios'
    id_comentario = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('Usuarios.id_usuario'), nullable=False)
    tipo = db.Column(db.String(10), nullable=False)
    id_referencia = db.Column(db.Integer, nullable=False)
    comentario = db.Column(db.String(400), nullable=False)
    data_comentario = db.Column(db.DateTime(timezone=True), server_default=func.now())
    
    parent_id = db.Column(db.Integer, db.ForeignKey('Comentarios.id_comentario'), nullable=True)
    
    replies = db.relationship(
        'Comentario', 
        backref=db.backref('parent', remote_side=[id_comentario]), 
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

# --- TABELA DE RECOMENDAÇÕES ---
class Recomendacoes(db.Model):
    __tablename__ = 'Recomendacoes'
    id_recomendacao = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('Usuarios.id_usuario'), nullable=False)
    titulo_sugerido = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(10), nullable=False)
    justificativa_texto = db.Column(db.String(500), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='pendente')
    data_solicitacao = db.Column(db.DateTime(timezone=True), server_default=func.now())