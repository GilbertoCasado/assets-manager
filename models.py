from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    
    # Relacionamentos
    assets = db.relationship('Asset', backref='owner', lazy=True)
    configs = db.relationship('Config', backref='owner', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Asset(db.Model):
    id = db.Column(db.String(8), primary_key=True)
    type = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    weight = db.Column(db.Float, default=1.0)
    quantity = db.Column(db.Float, default=0.0)
    value = db.Column(db.Float, default=0.0) # Para Renda Fixa
    
    # FK para Usuário
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.type.title() if self.type else self.type,
            "name": self.name,
            "weight": self.weight,
            "quantity": self.quantity,
            "value": self.value
        }

class Config(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    aporte = db.Column(db.Float, default=0.0)
    
    # FK para Usuário
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
