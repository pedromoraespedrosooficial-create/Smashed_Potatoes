import os
from flask import Flask
from models import db
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    print("Conectando ao banco de dados...")
    # Cria todas as tabelas definidas em models.py
    db.create_all()
    print("Tabelas criadas com sucesso!")

    # Opcional: Criar um usuário admin
    from models import User
    admin_email = "admin@smashed.com"
    if not User.query.filter_by(email=admin_email).first():
        print("Criando usuário admin...")
        admin_user = User(
            nome="Admin",
            email=admin_email,
            senha="admin123", # Lembre-se, isso será 'hasheado'
            tipo_usuario="admin"
        )
        db.session.add(admin_user)
        db.session.commit()
        
        # Sincroniza o ID
        admin_user.id_usuario = admin_user.id
        db.session.commit()
        
        print("Usuário admin (admin@smashed.com / admin123) criado!")
    else:
        print("Usuário admin já existe.")