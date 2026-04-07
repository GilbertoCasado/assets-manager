import os
import logging
from flask import Flask
from extensions import db, migrate, login_manager
from routes import main_bp
from models import User

def create_app():
    app = Flask(__name__, template_folder="templates")
    app.secret_key = os.environ.get("SECRET_KEY", "assets-manager-secret")

    # Configurações do Banco de Dados
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'assets.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Inicializa Extensões
    db.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Registra Blueprints
    app.register_blueprint(main_bp)

    # Logging
    logging.basicConfig(level=logging.INFO)

    # Inicializa Banco
    with app.app_context():
        db.create_all()

    return app
