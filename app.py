import os
import logging
from flask import Flask
from extensions import db
from routes import main_bp
from services import migrate_from_json

def create_app():
    app = Flask(__name__, template_folder="templates")
    app.secret_key = os.environ.get("SECRET_KEY", "assets-manager-secret")

    # Configurações do Banco de Dados
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'assets.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Inicializa Extensões
    db.init_app(app)

    # Registra Blueprints
    app.register_blueprint(main_bp)

    # Logging
    logging.basicConfig(level=logging.INFO)

    # Inicializa Banco e Migrações
    with app.app_context():
        db.create_all()
        migrate_from_json()

    return app
