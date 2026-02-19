from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DateField, SelectField, FloatField, SelectMultipleField, BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional
from wtforms.fields import DateTimeLocalField

class RegistrationForm(FlaskForm):
    username = StringField('Nombre de usuario', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirmar contraseña', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Registrarse')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Contraseña', validators=[DataRequired()])
    submit = SubmitField('Iniciar sesión')

class ProfileForm(FlaskForm):
    username = StringField('Nombre de usuario', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Actualizar perfil')

class TaskForm(FlaskForm):
    title = StringField('Título', validators=[DataRequired(), Length(max=120)])
    description = TextAreaField('Descripción', validators=[Optional(), Length(max=1000)])
    due_date = DateField('Fecha límite', validators=[Optional()])
    priority = SelectField('Prioridad', choices=[('high', 'Alta'), ('medium', 'Media'), ('low', 'Baja')], default='medium')
    status = SelectField('Estado', choices=[('pending', 'Pendiente'), ('in_progress', 'En progreso'), ('completed', 'Completada')], default='pending')
    category = StringField('Categoría', validators=[Optional(), Length(max=50)])
    assigned_to = SelectField('Asignar a', coerce=int, validators=[Optional()])
    submit = SubmitField('Guardar tarea')

class ClienteForm(FlaskForm):
    nombre = StringField('Nombre', validators=[DataRequired(), Length(max=120)])
    email = StringField('Email', validators=[Optional(), Email(), Length(max=120)])
    telefono = StringField('Teléfono', validators=[Optional(), Length(max=30)])
    empresa = StringField('Empresa', validators=[Optional(), Length(max=120)])
    notas = TextAreaField('Notas', validators=[Optional(), Length(max=1000)])
    submit = SubmitField('Guardar cliente')

class CitaForm(FlaskForm):
    titulo = StringField('Título', validators=[DataRequired(), Length(max=120)])
    descripcion = TextAreaField('Descripción', validators=[Optional(), Length(max=1000)])
    fecha_inicio = DateTimeLocalField('Fecha y hora de inicio', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    fecha_fin = DateTimeLocalField('Fecha y hora de fin', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    estado = SelectField('Estado', choices=[('pendiente', 'Pendiente'), ('confirmada', 'Confirmada'), ('cancelada', 'Cancelada'), ('completada', 'Completada')], default='pendiente')
    ubicacion = StringField('Ubicación', validators=[Optional(), Length(max=255)])
    notas = TextAreaField('Notas', validators=[Optional(), Length(max=1000)])
    cliente_id = SelectField('Cliente', coerce=int, validators=[DataRequired()])
    usuario_id = SelectField('Usuario asignado', coerce=int, validators=[DataRequired()])
    grupo_id = SelectField('Grupo de clientes', coerce=int, validators=[Optional()])
    repetir_cada = SelectField('Frecuencia', choices=[('none', 'No repetir'), ('daily', 'Diaria'), ('weekly', 'Semanal'), ('monthly', 'Mensual')], default='none')
    repetir_hasta = DateField('Repetir hasta', format='%Y-%m-%d', validators=[Optional()])
    submit = SubmitField('Guardar cita')

    def __init__(self, *args, **kwargs):
        super(CitaForm, self).__init__(*args, **kwargs)
        from models import Cliente, User, GrupoCliente
        self.cliente_id.choices = [(c.id, c.nombre) for c in Cliente.query.order_by(Cliente.nombre)]
        self.usuario_id.choices = [(u.id, u.username) for u in User.query.order_by(User.username)]
        self.grupo_id.choices = [(0, '-- Sin grupo --')] + [(g.id, g.nombre) for g in GrupoCliente.query.order_by(GrupoCliente.nombre)]

class FacturaForm(FlaskForm):
    cliente_id = SelectField('Cliente', coerce=int, validators=[DataRequired()])
    fecha = DateField('Fecha de emisión', validators=[DataRequired()])
    numero = StringField('Número de factura', validators=[DataRequired(), Length(max=20)])
    concepto = StringField('Concepto', validators=[DataRequired(), Length(max=255)])
    importe = StringField('Importe', validators=[DataRequired(), Length(max=20)])
    notas = TextAreaField('Notas', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Generar factura')

class VentaForm(FlaskForm):
    nombre = StringField('Nombre del Agente', validators=[DataRequired()])
    fecha = DateField('Fecha', validators=[DataRequired()])
    lugar = StringField('Lugar', validators=[DataRequired()])
    cantidad = FloatField('Cantidad', validators=[DataRequired()])
    cliente_id = SelectField('Cliente', coerce=int, validators=[Optional()])
    submit = SubmitField('Registrar Venta')

    def __init__(self, *args, **kwargs):
        super(VentaForm, self).__init__(*args, **kwargs)
        from models import Cliente
        self.cliente_id.choices = [(0, '-- Seleccionar Cliente --')] + [(c.id, c.nombre) for c in Cliente.query.order_by('nombre')]

class AdminPasswordChangeForm(FlaskForm):
    password = PasswordField('Nueva contraseña', validators=[DataRequired(), Length(min=6)])
    submit = SubmitField('Cambiar contraseña')

class GrupoClienteForm(FlaskForm):
    nombre = StringField('Nombre del grupo', validators=[DataRequired(), Length(max=120)])
    notas = TextAreaField('Notas', validators=[Optional(), Length(max=1000)])
    clientes = SelectMultipleField('Clientes', coerce=int, validators=[Optional()])
    es_privado = BooleanField('Grupo privado (solo tú puedes verlo)')
    submit = SubmitField('Guardar grupo')

    def __init__(self, *args, **kwargs):
        super(GrupoClienteForm, self).__init__(*args, **kwargs)
        from models import Cliente
        self.clientes.choices = [(c.id, c.nombre) for c in Cliente.query.order_by(Cliente.nombre)]

class TransferirGrupoForm(FlaskForm):
    usuario_id = SelectField('Transferir a usuario', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Transferir grupo')

    def __init__(self, *args, **kwargs):
        super(TransferirGrupoForm, self).__init__(*args, **kwargs)
        from models import User
        self.usuario_id.choices = [(u.id, u.username) for u in User.query.order_by(User.username)] 