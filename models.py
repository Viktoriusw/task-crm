from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from sqlalchemy import Table, Column, Integer, ForeignKey, Boolean, Text

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    tasks = db.relationship('Task', backref='user', lazy=True, foreign_keys='Task.user_id')
    role = db.Column(db.String(20), nullable=False, default='user')  # admin, manager, user

    def get_id(self):
        return str(self.id)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(10), nullable=False, default='medium')
    status = db.Column(db.String(20), nullable=False, default='pending')
    category = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_to_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # usuario asignado
    assigned_to = db.relationship('User', foreign_keys=[assigned_to_id], backref='assigned_tasks')

class Cliente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True)
    telefono = db.Column(db.String(30))
    empresa = db.Column(db.String(120))
    notas = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    citas = db.relationship('Cita', backref='cliente', lazy=True)

class Cita(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.Text)
    fecha_inicio = db.Column(db.DateTime, nullable=False)
    fecha_fin = db.Column(db.DateTime)
    estado = db.Column(db.String(20), nullable=False, default='pendiente')  # pendiente, confirmada, cancelada, completada
    ubicacion = db.Column(db.String(255))
    notas = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    cliente_id = db.Column(db.Integer, db.ForeignKey('cliente.id'), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # usuario asignado
    usuario = db.relationship('User', foreign_keys=[usuario_id], backref='citas_asignadas')
    grupo_cliente_id = db.Column(db.Integer, db.ForeignKey('grupo_cliente.id'))

class Factura(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    concepto = db.Column(db.String(255), nullable=False)
    importe = db.Column(db.String(20), nullable=False)
    notas = db.Column(db.Text)
    cliente_id = db.Column(db.Integer, db.ForeignKey('cliente.id'), nullable=False)
    cliente = db.relationship('Cliente', backref='facturas')
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    usuario = db.relationship('User', backref='facturas_emitidas')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Venta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)  # Nombre del agente comercial
    fecha = db.Column(db.Date, nullable=False)
    lugar = db.Column(db.String(120), nullable=False)
    cantidad = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    usuario = db.relationship('User', backref='ventas_registradas')
    cliente_id = db.Column(db.Integer, db.ForeignKey('cliente.id'))
    cliente = db.relationship('Cliente', backref='ventas')

# Tabla intermedia para la relación muchos-a-muchos entre grupos y clientes
grupo_cliente_cliente = db.Table('grupo_cliente_cliente',
    db.Column('grupo_id', db.Integer, db.ForeignKey('grupo_cliente.id'), primary_key=True),
    db.Column('cliente_id', db.Integer, db.ForeignKey('cliente.id'), primary_key=True)
)

class GrupoCliente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    notas = db.Column(db.Text)
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Dueño del grupo
    usuario = db.relationship('User', foreign_keys=[usuario_id], backref='grupos_propios')
    es_privado = db.Column(db.Boolean, default=True)  # Si es privado o compartido
    transferido_a_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # Si se transfiere a otro usuario
    transferido_a = db.relationship('User', foreign_keys=[transferido_a_id], backref='grupos_transferidos')
    clientes = db.relationship('Cliente', secondary=grupo_cliente_cliente, backref='grupos')
    citas = db.relationship('Cita', backref='grupo_cliente', lazy=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow) 