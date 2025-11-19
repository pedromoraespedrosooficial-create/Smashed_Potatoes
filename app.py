import os
import re # <-- (NOVO!) ADICIONE ESTE IMPORT
import secrets
import string
import collections
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps
from dotenv import load_dotenv
# (MUDANÇA!) ADICIONE 'not_' AO SEU IMPORT DO SQLALCHEMY
from models import db, User, Filme, Serie, Comentario, Avaliacoes, Favoritos, WatchLater, PasswordResetRequests, Recomendacoes
import random # <-- ADICIONE ESTE IMPORT
from sqlalchemy import or_, union, select, literal_column, not_

# --- CONFIGURAÇÃO INICIAL ---
load_dotenv()
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicializa as extensões
db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Você precisa estar logado para acessar esta página.'
login_manager.login_message_category = 'info'

# (NOVO!) FILTRO CUSTOMIZADO PARA CONVERTER URLS DO YOUTUBE
@app.template_filter('to_embed')
def get_youtube_embed_url(url):
    if not url:
        return ""
    # Regex para encontrar o ID do vídeo em qualquer formato de URL
    regex = r'(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:[^\/\n\s]+\/\S+\/|(?:v|e(?:mbed)?)\/|\S*?[?&]v=)|youtu\.be\/)([a-zA-Z0-9_-]{11})'
    match = re.search(regex, url)
    if match:
        video_id = match.group(1)
        return f'https://www.youtube.com/embed/{video_id}'
    return "" # Retorna vazio se não for um link válido

# --- GERENCIAMENTO DE LOGIN ---
@login_manager.user_loader
def load_user(user_id):
    return User.query.filter_by(id_usuario=int(user_id)).first()

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.tipo_usuario != 'admin':
            flash('Acesso restrito a administradores.', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

# --- ROTAS DE AUTENTICAÇÃO ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(senha):
            login_user(user)
            flash('Login realizado com sucesso!', 'success')
            
            req = PasswordResetRequests.query.filter_by(
                id_usuario=user.id_usuario,
                status='aprovada',
                generated_temp_password=senha
            ).first()
            
            if req:
                db.session.delete(req)
                db.session.commit()
                flash('Login com senha temporária. Recomendamos alterar sua senha imediatamente.', 'info')
                return redirect(url_for('meu_perfil')) 

            return redirect(url_for('home'))
        else:
            flash('Email ou senha inválidos.', 'danger')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))

    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')

        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Este email já está cadastrado.', 'danger')
            return redirect(url_for('register'))

        new_user = User(nome=nome, email=email, senha=senha, tipo_usuario='usuario')
        db.session.add(new_user)
        db.session.commit()
        
        new_user.id_usuario = new_user.id
        db.session.commit()

        flash('Conta criada com sucesso! Faça o login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Você saiu da sua conta.', 'info')
    return redirect(url_for('home'))

# --- ROTA DE PERFIL DO USUÁRIO ---
@app.route('/meu-perfil', methods=['GET', 'POST'])
@login_required
def meu_perfil():
    user = current_user
    
    if request.method == 'POST':
        user.nome = request.form.get('nome')
        novo_email = request.form.get('email')
        
        if novo_email != user.email:
            email_existente = User.query.filter_by(email=novo_email).first()
            if email_existente:
                flash('Este e-mail já está em uso por outra conta.', 'danger')
                return redirect(url_for('meu_perfil'))
            user.email = novo_email
            flash('E-mail atualizado com sucesso.', 'success')

        senha_atual = request.form.get('senha_atual')
        nova_senha = request.form.get('nova_senha')
        confirmar_senha = request.form.get('confirmar_senha')

        if nova_senha:
            if not user.check_password(senha_atual):
                flash('Sua senha atual está incorreta. A senha não foi alterada.', 'danger')
                return redirect(url_for('meu_perfil'))
            
            if nova_senha != confirmar_senha:
                flash('As novas senhas não coincidem. A senha não foi alterada.', 'danger')
                return redirect(url_for('meu_perfil'))
            
            user.set_password(nova_senha)
            flash('Senha alterada com sucesso!', 'success')
        
        db.session.commit()
        
        if not nova_senha:
            flash('Perfil atualizado com sucesso!', 'success')
            
        return redirect(url_for('meu_perfil'))

    return render_template('meu_perfil.html')

# --- ROTAS DE RESET DE SENHA (FLUXO COMPLETO) ---
@app.route('/request-reset', methods=['GET', 'POST'])
def request_reset():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        justification = request.form.get('justification')
        
        user = User.query.filter_by(nome=username).first()
        
        if user:
            existing_request = PasswordResetRequests.query.filter_by(id_usuario=user.id_usuario, status='pendente').first()
            if existing_request:
                flash('Você já tem uma solicitação de redefinição pendente.', 'info')
                return redirect(url_for('login'))

            nova_solicitacao = PasswordResetRequests(
                id_usuario=user.id_usuario,
                username=user.nome,
                justification_text=justification
            )
            db.session.add(nova_solicitacao)
            db.session.commit()
            
        flash('Se este nome de usuário estiver cadastrado, uma solicitação de redefinição será enviada ao administrador.', 'info')
        return redirect(url_for('login'))

    return render_template('request_reset.html')

@app.route('/verificar-solicitacao', methods=['GET', 'POST'])
def verificar_solicitacao():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        
        if not user:
            flash('Nenhum usuário encontrado com este e-mail.', 'danger')
            return render_template('verificar_solicitacao.html', request_info=None)

        req = PasswordResetRequests.query.filter_by(id_usuario=user.id_usuario).order_by(PasswordResetRequests.data_solicitacao.desc()).first()

        if not req:
            flash('Nenhuma solicitação de redefinição encontrada para este usuário.', 'info')
            return render_template('verificar_solicitacao.html', request_info=None)
        
        return render_template('verificar_solicitacao.html', request_info=req)

    return render_template('verificar_solicitacao.html', request_info=None)


# --- ROTAS PRINCIPAIS (PÁGINAS) ---

# (MUDANÇA AQUI!) Rota 'home' 100% corrigida
@app.route('/')
def home():
    # --- Lógica do Trailer Aleatório (NOVO E SIMPLES) ---
    
    # 1. Busca todos os itens que TÊM um trailer (ignora nulo E vazio)
    filmes_com_trailer = Filme.query.filter(Filme.url_trailer.isnot(None), not_(Filme.url_trailer == '')).all()
    series_com_trailer = Serie.query.filter(Serie.url_trailer.isnot(None), not_(Serie.url_trailer == '')).all()
    all_items_com_trailer = filmes_com_trailer + series_com_trailer

    # 2. Escolhe UM item aleatório da lista
    random_trailer_item = None
    if all_items_com_trailer: # Garante que a lista não está vazia
        random_trailer_item = random.choice(all_items_com_trailer)

    # --- Lógica dos Grids (Sem alteração) ---
    todos_filmes = Filme.query.all()
    todas_series = Serie.query.all()
    
    filmes_sorted_by_rating = sorted(todos_filmes, key=lambda f: f.avaliacao_media, reverse=True)
    series_sorted_by_rating = sorted(todas_series, key=lambda s: s.avaliacao_media, reverse=True)
    
    filmes_grid = filmes_sorted_by_rating[:6]
    series_grid = series_sorted_by_rating[:6]
    
    return render_template('home.html', 
                           random_item=random_trailer_item, # <--- Nova variável
                           filmes=filmes_grid, 
                           series=series_grid)

@app.route('/filmes')
def filmes():
    categoria = request.args.get('categoria')
    query = Filme.query
    
    if categoria:
        query = query.filter(Filme.categoria.ilike(f"%{categoria}%"))
    
    todos_filmes = query.all()
    
    categorias_db = db.session.query(Filme.categoria).distinct().all()
    categorias_set = set()
    
    for cat_tuple in categorias_db:
        if cat_tuple[0]:
            partes = cat_tuple[0].split('/')
            for parte in partes:
                categorias_set.add(parte.strip())
    
    categorias = sorted(list(categorias_set))
    
    return render_template('filmes.html', 
                           filmes=todos_filmes, 
                           categorias=categorias, 
                           categoria_selecionada=categoria)

@app.route('/series')
def series():
    categoria = request.args.get('categoria')
    query = Serie.query

    if categoria:
        query = query.filter(Serie.categoria.ilike(f"%{categoria}%"))
        
    todas_series = query.all()
    
    categorias_db = db.session.query(Serie.categoria).distinct().all()
    categorias_set = set()
    
    for cat_tuple in categorias_db:
        if cat_tuple[0]:
            partes = cat_tuple[0].split('/')
            for parte in partes:
                categorias_set.add(parte.strip())
                
    categorias = sorted(list(categorias_set))
    
    return render_template('series.html', 
                           series=todas_series,
                           categorias=categorias,
                           categoria_selecionada=categoria)

@app.route('/sobre')
def sobre():
    return render_template('sobre.html')

@app.route('/recomendar', methods=['GET', 'POST'])
@login_required
def recomendar():
    if request.method == 'POST':
        nova_recomendacao = Recomendacoes(
            id_usuario = current_user.id_usuario,
            titulo_sugerido = request.form.get('titulo_sugerido'),
            tipo = request.form.get('tipo'),
            justificativa_texto = request.form.get('justificativa_texto')
        )
        db.session.add(nova_recomendacao)
        db.session.commit()
        flash('Obrigado! Sua recomendação foi enviada para análise.', 'success')
        return redirect(url_for('home'))

    return render_template('recomendar.html')


# --- ROTA DE PESQUISA ---
@app.route('/search')
def search():
    query = request.args.get('query')
    if not query:
        flash('Digite algo para pesquisar.', 'info')
        return redirect(request.referrer or url_for('home'))
    
    search_term = f"%{query}%"
    
    filmes_encontrados = Filme.query.filter(
        or_(Filme.nome.ilike(search_term), Filme.descricao.ilike(search_term), Filme.categoria.ilike(search_term))
    ).all()
    
    series_encontradas = Serie.query.filter(
        or_(Serie.nome.ilike(search_term), Serie.descricao.ilike(search_term), Serie.categoria.ilike(search_term))
    ).all()
    
    return render_template('search_results.html', 
                           query=query, 
                           filmes=filmes_encontrados, 
                           series=series_encontradas)


# --- ROTAS DE DETALHES (PÁGINA INDIVIDUAL) ---
@app.route('/filme/<int:id>')
def detalhes_filme(id):
    filme = Filme.query.get_or_404(id)
    user_rating = None
    is_favorited = False
    is_on_watch_list = False 
    
    if current_user.is_authenticated:
        user_rating = Avaliacoes.query.filter_by(
            id_usuario=current_user.id_usuario,
            tipo='filme',
            id_referencia=id
        ).first()
        is_favorited = Favoritos.query.filter_by(
            id_usuario=current_user.id_usuario,
            tipo='filme',
            id_referencia=id
        ).first() is not None
        is_on_watch_list = WatchLater.query.filter_by(
            id_usuario=current_user.id_usuario,
            tipo='filme',
            id_referencia=id
        ).first() is not None
    
    all_ratings = filme.avaliacoes.all()
    total_avaliacoes = len(all_ratings)
    rating_counts = collections.Counter(r.nota for r in all_ratings)
    rating_breakdown = sorted(rating_counts.items(), key=lambda item: item[0], reverse=True)

    return render_template('detalhes.html', 
                           item=filme, 
                           tipo='filme', 
                           user_rating=user_rating, 
                           Comentario=Comentario,
                           is_favorited=is_favorited,
                           is_on_watch_list=is_on_watch_list,
                           total_avaliacoes=total_avaliacoes,
                           rating_breakdown=rating_breakdown)

@app.route('/serie/<int:id>')
def detalhes_serie(id):
    serie = Serie.query.get_or_404(id)
    user_rating = None
    is_favorited = False
    is_on_watch_list = False
    
    if current_user.is_authenticated:
        user_rating = Avaliacoes.query.filter_by(
            id_usuario=current_user.id_usuario,
            tipo='serie',
            id_referencia=id
        ).first()
        is_favorited = Favoritos.query.filter_by(
            id_usuario=current_user.id_usuario,
            tipo='serie',
            id_referencia=id
        ).first() is not None
        is_on_watch_list = WatchLater.query.filter_by(
            id_usuario=current_user.id_usuario,
            tipo='serie',
            id_referencia=id
        ).first() is not None
        
    all_ratings = serie.avaliacoes.all()
    total_avaliacoes = len(all_ratings)
    rating_counts = collections.Counter(r.nota for r in all_ratings)
    rating_breakdown = sorted(rating_counts.items(), key=lambda item: item[0], reverse=True)
    
    return render_template('detalhes.html', 
                           item=serie, 
                           tipo='serie', 
                           user_rating=user_rating, 
                           Comentario=Comentario,
                           is_favorited=is_favorited,
                           is_on_watch_list=is_on_watch_list,
                           total_avaliacoes=total_avaliacoes,
                           rating_breakdown=rating_breakdown)

# --- ROTAS DE ADMIN (CRUD) ---
@app.route('/admin')
@login_required
@admin_required
def admin_panel():
    users = User.query.all()
    filmes = Filme.query.all()
    series = Serie.query.all()
    
    pending_requests = PasswordResetRequests.query.filter_by(status='pendente').all()
    pending_request_user_ids = [req.id_usuario for req in pending_requests]
    all_requests = PasswordResetRequests.query.order_by(PasswordResetRequests.data_solicitacao.desc()).all()
    
    all_recomendacoes = Recomendacoes.query.order_by(Recomendacoes.data_solicitacao.desc()).all()
    
    return render_template('admin_panel.html', 
                           users=users, 
                           filmes=filmes, 
                           series=series,
                           all_requests=all_requests,
                           pending_request_user_ids=pending_request_user_ids,
                           all_recomendacoes=all_recomendacoes)


# --- ROTAS DE REVISÃO DE SENHA ---

@app.route('/admin/request/<int:request_id>')
@login_required
@admin_required
def admin_review_request(request_id):
    req = PasswordResetRequests.query.get_or_404(request_id)
    return render_template('admin_review_request.html', request=req)

@app.route('/admin/request/approve/<int:request_id>', methods=['POST'])
@login_required
@admin_required
def admin_approve_request(request_id):
    req = PasswordResetRequests.query.get_or_404(request_id)
    user = User.query.get_or_404(req.id_usuario)
    
    alphabet = string.ascii_letters + string.digits + "@#$!"
    temp_password = ''.join(secrets.choice(alphabet) for i in range(10))
    
    user.set_password(temp_password)
    
    req.status = 'aprovada'
    req.generated_temp_password = temp_password
    
    db.session.commit()
    
    flash(f"Solicitação de '{user.nome}' APROVADA. O usuário agora pode ver a nova senha.", 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/request/reject/<int:request_id>', methods=['POST'])
@login_required
@admin_required
def admin_reject_request(request_id):
    req = PasswordResetRequests.query.get_or_404(request_id)
    
    req.status = 'rejeitada'
    db.session.commit()
    
    flash(f"Solicitação de '{req.username}' foi REJEITADA.", 'info')
    return redirect(url_for('admin_panel'))

# --- ROTAS DE REVISÃO DE RECOMENDAÇÕES ---
@app.route('/admin/recomendacao/marcar/<int:id>/<string:status>', methods=['POST'])
@login_required
@admin_required
def admin_marcar_recomendacao(id, status):
    if status not in ['adicionado', 'rejeitado', 'pendente']:
        flash('Status inválido.', 'danger')
        return redirect(url_for('admin_panel'))
        
    req = Recomendacoes.query.get_or_404(id)
    req.status = status
    db.session.commit()
    
    flash(f'Recomendação de "{req.titulo_sugerido}" marcada como "{status}".', 'success')
    return redirect(url_for('admin_panel'))


# --- CRUD DE FILMES ---
@app.route('/filme/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_filme():
    if request.method == 'POST':
        novo_filme = Filme(
            nome=request.form.get('nome'),
            descricao=request.form.get('descricao'),
            categoria=request.form.get('categoria'),
            bilheteria=request.form.get('bilheteria'),
            url_trailer=request.form.get('url_trailer'),
            url_recomendacao=request.form.get('url_recomendacao'),
            url_poster=request.form.get('url_poster')
        )
        db.session.add(novo_filme)
        db.session.commit()
        flash('Filme adicionado com sucesso!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('add_filme.html') 

@app.route('/filme/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_filme(id):
    filme = Filme.query.get_or_404(id)
    if request.method == 'POST':
        filme.nome = request.form.get('nome')
        filme.descricao = request.form.get('descricao')
        filme.categoria = request.form.get('categoria')
        filme.bilheteria = request.form.get('bilheteria')
        filme.url_trailer = request.form.get('url_trailer')
        filme.url_recomendacao = request.form.get('url_recomendacao')
        filme.url_poster = request.form.get('url_poster')
        db.session.commit()
        flash('Filme atualizado com sucesso!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('edit_filme.html', filme=filme)

@app.route('/filme/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_filme(id):
    filme = Filme.query.get_or_404(id)
    WatchLater.query.filter_by(tipo='filme', id_referencia=id).delete()
    Favoritos.query.filter_by(tipo='filme', id_referencia=id).delete()
    Comentario.query.filter_by(tipo='filme', id_referencia=id).delete()
    Avaliacoes.query.filter_by(tipo='filme', id_referencia=id).delete()
    db.session.delete(filme)
    db.session.commit()
    flash('Filme excluído com sucesso!', 'success')
    return redirect(url_for('admin_panel'))

# --- CRUD DE SÉRIES ---
@app.route('/serie/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_serie():
    if request.method == 'POST':
        nova_serie = Serie(
            nome=request.form.get('nome'),
            descricao=request.form.get('descricao'),
            categoria=request.form.get('categoria'),
            streaming=request.form.get('streaming'),
            url_trailer=request.form.get('url_trailer'),
            url_recomendacao=request.form.get('url_recomendacao'),
            url_poster=request.form.get('url_poster')
        )
        db.session.add(nova_serie)
        db.session.commit()
        flash('Série adicionada com sucesso!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('add_serie.html')

@app.route('/serie/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_serie(id):
    serie = Serie.query.get_or_404(id)
    if request.method == 'POST':
        serie.nome = request.form.get('nome')
        serie.descricao = request.form.get('descricao')
        serie.categoria = request.form.get('categoria')
        serie.streaming = request.form.get('streaming')
        serie.url_trailer = request.form.get('url_trailer')
        serie.url_recomendacao = request.form.get('url_recomendacao')
        serie.url_poster = request.form.get('url_poster')
        db.session.commit()
        flash('Série atualizada com sucesso!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('edit_serie.html', serie=serie)

@app.route('/serie/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_serie(id):
    serie = Serie.query.get_or_404(id) 
    WatchLater.query.filter_by(tipo='serie', id_referencia=id).delete()
    Favoritos.query.filter_by(tipo='serie', id_referencia=id).delete()
    Comentario.query.filter_by(tipo='serie', id_referencia=id).delete()
    Avaliacoes.query.filter_by(tipo='serie', id_referencia=id).delete()
    db.session.delete(serie)
    db.session.commit()
    flash('Série excluída com sucesso!', 'success')
    return redirect(url_for('admin_panel'))

# --- CRUD DE USUÁRIOS ---
@app.route('/user/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_user():
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        tipo_usuario = request.form.get('tipo_usuario')
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Este email já está cadastrado.', 'danger')
            return redirect(url_for('add_user'))
        if not senha:
            flash('O campo senha é obrigatório.', 'danger')
            return redirect(url_for('add_user'))
        new_user = User(nome=nome, email=email, senha=senha, tipo_usuario=tipo_usuario)
        db.session.add(new_user)
        db.session.commit()
        new_user.id_usuario = new_user.id
        db.session.commit()
        flash('Usuário criado com sucesso!', 'success')
        return redirect(url_for('admin_panel'))
    return render_template('add_user.html')

@app.route('/user/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(id):
    user = User.query.get_or_404(id)
    if request.method == 'POST':
        user.nome = request.form.get('nome')
        user.email = request.form.get('email')
        user.tipo_usuario = request.form.get('tipo_usuario')
        nova_senha = request.form.get('senha')
        
        if nova_senha:
            user.set_password(nova_senha)
            flash('Senha do usuário atualizada manualmente.', 'success')
        else:
            flash('Usuário atualizado com sucesso!', 'success')
            
        db.session.commit()
        return redirect(url_for('admin_panel'))
    return render_template('edit_user.html', user=user)

@app.route('/user/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_user(id):
    user_to_delete = User.query.get_or_404(id)
    if user_to_delete.id == current_user.id:
        flash('Você não pode excluir sua própria conta de admin!', 'danger')
        return redirect(url_for('admin_panel'))
    
    Recomendacoes.query.filter_by(id_usuario=user_to_delete.id_usuario).delete()
    PasswordResetRequests.query.filter_by(id_usuario=user_to_delete.id_usuario).delete()
    WatchLater.query.filter_by(id_usuario=user_to_delete.id_usuario).delete()
    Favoritos.query.filter_by(id_usuario=user_to_delete.id_usuario).delete()
    Comentario.query.filter_by(id_usuario=user_to_delete.id_usuario).delete()
    Avaliacoes.query.filter_by(id_usuario=user_to_delete.id_usuario).delete()
    
    db.session.delete(user_to_delete)
    db.session.commit()
    flash('Usuário excluído com sucesso!', 'success')
    return redirect(url_for('admin_panel'))

# --- ROTAS DE INTERAÇÃO (COMENTÁRIO, AVALIAÇÃO, FAVORITO) ---

@app.route('/add_comment', methods=['POST'])
@login_required
def add_comment():
    tipo = request.form.get('tipo')
    id_referencia = request.form.get('id_referencia')
    comentario_texto = request.form.get('comentario')
    parent_id_str = request.form.get('parent_id')
    parent_id = int(parent_id_str) if parent_id_str else None

    if not all([tipo, id_referencia, comentario_texto]):
        flash('Erro ao enviar comentário.', 'danger')
        return redirect(request.referrer)
    
    novo_comentario = Comentario(
        id_usuario = current_user.id_usuario,
        tipo = tipo,
        id_referencia = id_referencia,
        comentario = comentario_texto,
        parent_id = parent_id
    )
    db.session.add(novo_comentario)
    db.session.commit()
    
    if parent_id:
        flash('Resposta adicionada!', 'success')
    else:
        flash('Comentário adicionado!', 'success')
        
    return redirect(request.referrer)

@app.route('/avaliar', methods=['POST'])
@login_required
def avaliar():
    tipo = request.form.get('tipo')
    id_referencia = request.form.get('id_referencia')
    nota = request.form.get('nota') 

    if not all([tipo, id_referencia, nota]):
        flash('Erro ao enviar avaliação.', 'danger')
        return redirect(request.referrer)

    try:
        nota_float = float(nota)
        if not 0.0 <= nota_float <= 100.0:
            raise ValueError("Nota fora do intervalo")
    except ValueError:
        flash('Nota inválida. Deve ser um número entre 0.0 e 100.0.', 'danger')
        return redirect(request.referrer)

    nota_final = round(nota_float, 1)

    avaliacao_existente = Avaliacoes.query.filter_by(
        id_usuario=current_user.id_usuario,
        tipo=tipo,
        id_referencia=id_referencia
    ).first()

    if avaliacao_existente:
        avaliacao_existente.nota = nota_final
        flash('Sua avaliação foi atualizada!', 'success')
    else:
        nova_avaliacao = Avaliacoes(
            id_usuario=current_user.id_usuario,
            tipo=tipo,
            id_referencia=id_referencia,
            nota=nota_final
        )
        db.session.add(nova_avaliacao)
        flash('Obrigado pela sua avaliação!', 'success')
    
    db.session.commit()
    return redirect(request.referrer)

@app.route('/favoritar', methods=['POST'])
@login_required
def favoritar():
    tipo = request.form.get('tipo')
    id_referencia = request.form.get('id_referencia')

    if not all([tipo, id_referencia]):
        flash('Erro ao favoritar.', 'danger')
        return redirect(request.referrer)

    favorito_existente = Favoritos.query.filter_by(
        id_usuario=current_user.id_usuario,
        tipo=tipo,
        id_referencia=id_referencia
    ).first()

    if favorito_existente:
        db.session.delete(favorito_existente)
        flash('Item removido dos favoritos.', 'info')
    else:
        novo_favorito = Favoritos(
            id_usuario=current_user.id_usuario,
            tipo=tipo,
            id_referencia=id_referencia
        )
        db.session.add(novo_favorito)
        flash('Item adicionado aos favoritos!', 'success')
    
    db.session.commit()
    return redirect(request.referrer)

@app.route('/toggle-watch-later', methods=['POST'])
@login_required
def toggle_watch_later():
    tipo = request.form.get('tipo')
    id_referencia = request.form.get('id_referencia')

    if not all([tipo, id_referencia]):
        flash('Erro ao adicionar na lista.', 'danger')
        return redirect(request.referrer)

    item_existente = WatchLater.query.filter_by(
        id_usuario=current_user.id_usuario,
        tipo=tipo,
        id_referencia=id_referencia
    ).first()

    if item_existente:
        db.session.delete(item_existente)
        flash('Item removido da sua lista "Assistir Depois".', 'info')
    else:
        novo_item = WatchLater(
            id_usuario=current_user.id_usuario,
            tipo=tipo,
            id_referencia=id_referencia
        )
        db.session.add(novo_item)
        flash('Item adicionado à sua lista "Assistir Depois"!', 'success')
    
    db.session.commit()
    return redirect(request.referrer)

# --- ROTA DA PÁGINA "MEUS FAVORITOS" ---
@app.route('/meus-favoritos')
@login_required
def meus_favoritos():
    favoritos_db = current_user.favoritos
    
    filmes_favoritos_ids = [f.id_referencia for f in favoritos_db if f.tipo == 'filme']
    series_favoritas_ids = [f.id_referencia for f in favoritos_db if f.tipo == 'serie']
    
    filmes = []
    if filmes_favoritos_ids:
        filmes = Filme.query.filter(Filme.id_filme.in_(filmes_favoritos_ids)).all()
        
    series = []
    if series_favoritas_ids:
        series = Serie.query.filter(Serie.id_serie.in_(series_favoritas_ids)).all()
        
    return render_template('meus_favoritos.html', filmes=filmes, series=series)

# --- ROTA DA PÁGINA "ASSISTIR DEPOIS" ---
@app.route('/assistir-depois')
@login_required
def assistir_depois():
    watch_later_db = current_user.watch_later_list
    
    filmes_ids = [item.id_referencia for item in watch_later_db if item.tipo == 'filme']
    series_ids = [item.id_referencia for item in watch_later_db if item.tipo == 'serie']
    
    filmes = []
    if filmes_ids:
        filmes = Filme.query.filter(Filme.id_filme.in_(filmes_ids)).all()
        
    series = []
    if series_ids:
        series = Serie.query.filter(Serie.id_serie.in_(series_ids)).all()
        
    return render_template('assistir_depois.html', filmes=filmes, series=series)


# --- Ponto de Entrada ---
if __name__ == '__main__':
    app.run(debug=True)