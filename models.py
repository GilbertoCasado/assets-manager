from extensions import db

class Asset(db.Model):
    id = db.Column(db.String(8), primary_key=True)
    type = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    weight = db.Column(db.Float, default=1.0)
    quantity = db.Column(db.Float, default=0.0)
    value = db.Column(db.Float, default=0.0) # Para Renda Fixa

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "weight": self.weight,
            "quantity": self.quantity,
            "value": self.value
        }

class Config(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    aporte = db.Column(db.Float, default=0.0)
