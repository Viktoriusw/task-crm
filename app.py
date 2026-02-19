import os
from flask import Flask, render_template, redirect, url_for, flash, request, abort, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from config import Config
from models import db, User, Task, Cliente, Cita, Factura, Venta, GrupoCliente
from forms import RegistrationForm, LoginForm, ProfileForm, TaskForm, ClienteForm, CitaForm, FacturaForm, VentaForm, AdminPasswordChangeForm, GrupoClienteForm, TransferirGrupoForm
from functools import wraps
import io
from weasyprint import HTML
from flask_migrate import Migrate
import plotly.graph_objects as go
import plotly.io as pio

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'

migrate = Migrate(app, db)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.context_processor
def inject_citas_proximas():
    if current_user.is_authenticated:
        from datetime import datetime, timedelta
        ahora = datetime.utcnow()
        fin_hoy = ahora.replace(hour=23, minute=59, second=59)
        prox_24h = ahora + timedelta(hours=24)
        # Citas de hoy
        citas_hoy = Cita.query.filter(
            Cita.usuario_id == current_user.id,
            Cita.fecha_inicio >= ahora,
            Cita.fecha_inicio <= fin_hoy,
            Cita.estado.in_(['pendiente', 'confirmada'])
        ).count()
        # Citas próximas 24h
        citas_24h = Cita.query.filter(
            Cita.usuario_id == current_user.id,
            Cita.fecha_inicio > fin_hoy,
            Cita.fecha_inicio <= prox_24h,
            Cita.estado.in_(['pendiente', 'confirmada'])
        ).count()
        return dict(citas_hoy=citas_hoy, citas_24h=citas_24h)
    return dict(citas_hoy=0, citas_24h=0)

@app.route('/')
@login_required
def index():
    if current_user.role == 'admin':
        # Estadísticas globales
        stats = {
            'total': Task.query.count(),
            'pending': Task.query.filter_by(status='pending').count(),
            'in_progress': Task.query.filter_by(status='in_progress').count(),
            'completed': Task.query.filter_by(status='completed').count(),
        }
        # Tareas próximas a vencer (próximos 7 días)
        today = datetime.utcnow().date()
        upcoming = Task.query.filter(
            Task.due_date != None,
            Task.due_date >= today,
            Task.due_date <= today + timedelta(days=7),
            Task.status != 'completed'
        ).order_by(Task.due_date).all()
        upcoming_tasks = []
        for t in upcoming:
            days_left = (t.due_date - today).days
            upcoming_tasks.append({
                'title': t.title,
                'due_date': t.due_date,
                'days_left': days_left
            })
        # Notificaciones globales
        notifications = []
        urgent_count = Task.query.filter_by(status='pending', priority='high').count()
        if urgent_count:
            notifications.append(f"Hay {urgent_count} tareas urgentes pendientes en el sistema.")
        # Citas próximas (hoy y próximas 24h)
        ahora = datetime.utcnow()
        fin_hoy = ahora.replace(hour=23, minute=59, second=59)
        prox_24h = ahora + timedelta(hours=24)
        citas_hoy = Cita.query.filter(
            Cita.fecha_inicio >= ahora,
            Cita.fecha_inicio <= fin_hoy,
            Cita.estado.in_(['pendiente', 'confirmada'])
        ).all()
        citas_24h = Cita.query.filter(
            Cita.fecha_inicio > fin_hoy,
            Cita.fecha_inicio <= prox_24h,
            Cita.estado.in_(['pendiente', 'confirmada'])
        ).all()
        # Listados globales
        all_tasks = Task.query.order_by(Task.created_at.desc()).limit(10).all()
        all_citas = Cita.query.order_by(Cita.fecha_inicio.desc()).limit(10).all()
        all_clientes = Cliente.query.order_by(Cliente.created_at.desc()).limit(10).all()
        all_facturas = Factura.query.order_by(Factura.fecha.desc()).limit(10).all()
        return render_template('index.html', stats=stats, upcoming_tasks=upcoming_tasks, notifications=notifications, citas_hoy=citas_hoy, citas_24h=citas_24h, all_tasks=all_tasks, all_citas=all_citas, all_clientes=all_clientes, all_facturas=all_facturas)
    # Dashboard principal
    stats = {
        'total': Task.query.filter_by(user_id=current_user.id).count(),
        'pending': Task.query.filter_by(user_id=current_user.id, status='pending').count(),
        'in_progress': Task.query.filter_by(user_id=current_user.id, status='in_progress').count(),
        'completed': Task.query.filter_by(user_id=current_user.id, status='completed').count(),
    }
    # Tareas próximas a vencer (próximos 7 días)
    today = datetime.utcnow().date()
    upcoming = Task.query.filter(
        Task.user_id == current_user.id,
        Task.due_date != None,
        Task.due_date >= today,
        Task.due_date <= today + timedelta(days=7),
        Task.status != 'completed'
    ).order_by(Task.due_date).all()
    upcoming_tasks = []
    for t in upcoming:
        days_left = (t.due_date - today).days
        upcoming_tasks.append({
            'title': t.title,
            'due_date': t.due_date,
            'days_left': days_left
        })
    # Notificaciones (ejemplo: tareas urgentes)
    notifications = []
    urgent_count = Task.query.filter_by(user_id=current_user.id, status='pending', priority='high').count()
    if urgent_count:
        notifications.append(f"Tienes {urgent_count} tareas urgentes pendientes.")
    # Notificaciones de citas próximas
    ahora = datetime.utcnow()
    fin_hoy = ahora.replace(hour=23, minute=59, second=59)
    prox_24h = ahora + timedelta(hours=24)
    citas_hoy = Cita.query.filter(
        Cita.usuario_id == current_user.id,
        Cita.fecha_inicio >= ahora,
        Cita.fecha_inicio <= fin_hoy,
        Cita.estado.in_(['pendiente', 'confirmada'])
    ).all()
    citas_24h = Cita.query.filter(
        Cita.usuario_id == current_user.id,
        Cita.fecha_inicio > fin_hoy,
        Cita.fecha_inicio <= prox_24h,
        Cita.estado.in_(['pendiente', 'confirmada'])
    ).all()
    return render_template('index.html', stats=stats, upcoming_tasks=upcoming_tasks, notifications=notifications, citas_hoy=citas_hoy, citas_24h=citas_24h)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash('El email ya está registrado.', 'danger')
            return render_template('register.html', form=form)
        if User.query.filter_by(username=form.username.data).first():
            flash('El nombre de usuario ya está en uso.', 'danger')
            return render_template('register.html', form=form)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=generate_password_hash(form.password.data)
        )
        db.session.add(user)
        db.session.commit()
        flash('Registro exitoso. Ahora puedes iniciar sesión.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash('Bienvenido de nuevo.', 'success')
            return redirect(url_for('index'))
        else:
            flash('Credenciales incorrectas.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada.', 'info')
    return redirect(url_for('login'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        if User.query.filter(User.email == form.email.data, User.id != current_user.id).first():
            flash('El email ya está registrado por otro usuario.', 'danger')
            return render_template('profile.html', form=form)
        if User.query.filter(User.username == form.username.data, User.id != current_user.id).first():
            flash('El nombre de usuario ya está en uso.', 'danger')
            return render_template('profile.html', form=form)
        current_user.username = form.username.data
        current_user.email = form.email.data
        db.session.commit()
        flash('Perfil actualizado.', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html', form=form)

# Helper para roles
def require_role(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/tasks')
@login_required
def tasks():
    # Mostrar tareas creadas por el usuario o asignadas a él
    query = Task.query.filter((Task.user_id == current_user.id) | (Task.assigned_to_id == current_user.id))
    assigned_to_id = request.args.get('assigned_to', type=int)
    if assigned_to_id:
        query = query.filter(Task.assigned_to_id == assigned_to_id)
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    priority = request.args.get('priority')
    if priority:
        query = query.filter_by(priority=priority)
    category = request.args.get('category')
    if category:
        query = query.filter(Task.category.ilike(f"%{category}%"))
    search = request.args.get('search')
    if search:
        query = query.filter((Task.title.ilike(f"%{search}%")) | (Task.description.ilike(f"%{search}%")))
    order_by = request.args.get('order_by', 'created_at')
    if order_by == 'due_date':
        query = query.order_by(Task.due_date.asc().nullslast())
    elif order_by == 'priority':
        query = query.order_by(Task.priority.desc())
    else:
        query = query.order_by(Task.created_at.desc())
    tasks = query.all()
    today = datetime.utcnow().date()
    for t in tasks:
        t.days_left = (t.due_date - today).days if t.due_date else '-'
    users = None
    if current_user.role in ['admin', 'manager']:
        users = User.query.order_by(User.username).all()
    assigned_to_selected = assigned_to_id
    return render_template('tasks.html', tasks=tasks, users=users, assigned_to_selected=assigned_to_selected)

@app.route('/tasks/create', methods=['GET', 'POST'])
@login_required
def create_task():
    form = TaskForm()
    # Si es admin o manager, puede asignar tareas
    if current_user.role in ['admin', 'manager']:
        users = User.query.filter(User.id != current_user.id).all()
        form.assigned_to.choices = [(u.id, u.username) for u in users]
        form.assigned_to.choices.insert(0, (0, 'Sin asignar'))
    else:
        form.assigned_to.choices = [(current_user.id, current_user.username)]
        form.assigned_to.data = current_user.id
    if form.validate_on_submit():
        assigned_to_id = form.assigned_to.data if form.assigned_to.data != 0 else None
        task = Task(
            title=form.title.data,
            description=form.description.data,
            due_date=form.due_date.data,
            priority=form.priority.data,
            status=form.status.data,
            category=form.category.data,
            user_id=current_user.id,
            assigned_to_id=assigned_to_id
        )
        db.session.add(task)
        db.session.commit()
        flash('Tarea creada exitosamente.', 'success')
        return redirect(url_for('tasks'))
    return render_template('task_form.html', form=form, title='Nueva Tarea')

@app.route('/tasks/<int:task_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    task = Task.query.get_or_404(task_id)
    # Solo el creador, el asignado, admin o manager pueden editar
    if not (task.user_id == current_user.id or task.assigned_to_id == current_user.id or current_user.role in ['admin', 'manager']):
        abort(403)
    form = TaskForm(obj=task)
    if current_user.role in ['admin', 'manager']:
        users = User.query.filter(User.id != current_user.id).all()
        form.assigned_to.choices = [(u.id, u.username) for u in users]
        form.assigned_to.choices.insert(0, (0, 'Sin asignar'))
    else:
        form.assigned_to.choices = [(current_user.id, current_user.username)]
    if form.validate_on_submit():
        assigned_to_id = form.assigned_to.data if form.assigned_to.data != 0 else None
        task.title = form.title.data
        task.description = form.description.data
        task.due_date = form.due_date.data
        task.priority = form.priority.data
        task.status = form.status.data
        task.category = form.category.data
        task.assigned_to_id = assigned_to_id
        db.session.commit()
        flash('Tarea actualizada.', 'success')
        return redirect(url_for('tasks'))
    if task.assigned_to_id:
        form.assigned_to.data = task.assigned_to_id
    return render_template('task_form.html', form=form, title='Editar Tarea')

@app.route('/tasks/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id != current_user.id:
        abort(403)
    db.session.delete(task)
    db.session.commit()
    flash('Tarea eliminada.', 'info')
    return redirect(url_for('tasks'))

@app.route('/users')
@login_required
@require_role('admin', 'manager')
def user_list():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('user_list.html', users=users)

@app.route('/users/<int:user_id>/toggle_active', methods=['POST'])
@login_required
@require_role('admin', 'manager')
def toggle_user_active(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('No puedes desactivar tu propio usuario.', 'warning')
        return redirect(url_for('user_list'))
    user.is_active = not user.is_active
    db.session.commit()
    flash(f'Usuario {"activado" if user.is_active else "desactivado"}.', 'info')
    return redirect(url_for('user_list'))

@app.route('/users/<int:user_id>/change_role', methods=['POST'])
@login_required
@require_role('admin', 'manager')
def change_user_role(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('No puedes cambiar tu propio rol.', 'warning')
        return redirect(url_for('user_list'))
    new_role = request.form.get('role')
    if new_role not in ['admin', 'manager', 'user']:
        flash('Rol no válido.', 'danger')
        return redirect(url_for('user_list'))
    user.role = new_role
    db.session.commit()
    flash(f'Rol de usuario cambiado a {new_role}.', 'success')
    return redirect(url_for('user_list'))

@app.route('/users/<int:user_id>/change_password', methods=['GET', 'POST'])
@login_required
@require_role('admin')
def admin_change_password(user_id):
    user = User.query.get_or_404(user_id)
    form = AdminPasswordChangeForm()
    if form.validate_on_submit():
        user.password_hash = generate_password_hash(form.password.data)
        db.session.commit()
        flash('Contraseña actualizada correctamente.', 'success')
        return redirect(url_for('user_list'))
    return render_template('admin_change_password.html', form=form, user=user)

@app.route('/clientes')
@login_required
def clientes():
    clientes = Cliente.query.order_by(Cliente.nombre).all()
    return render_template('clientes.html', clientes=clientes)

@app.route('/clientes/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_cliente():
    form = ClienteForm()
    if form.validate_on_submit():
        cliente = Cliente(
            nombre=form.nombre.data,
            email=form.email.data,
            telefono=form.telefono.data,
            empresa=form.empresa.data,
            notas=form.notas.data
        )
        db.session.add(cliente)
        db.session.commit()
        flash('Cliente creado exitosamente.', 'success')
        return redirect(url_for('clientes'))
    return render_template('cliente_form.html', form=form, title='Nuevo Cliente')

@app.route('/clientes/<int:cliente_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_cliente(cliente_id):
    cliente = Cliente.query.get_or_404(cliente_id)
    form = ClienteForm(obj=cliente)
    if form.validate_on_submit():
        cliente.nombre = form.nombre.data
        cliente.email = form.email.data
        cliente.telefono = form.telefono.data
        cliente.empresa = form.empresa.data
        cliente.notas = form.notas.data
        db.session.commit()
        flash('Cliente actualizado.', 'success')
        return redirect(url_for('clientes'))
    return render_template('cliente_form.html', form=form, title='Editar Cliente')

@app.route('/clientes/<int:cliente_id>/eliminar', methods=['POST'])
@login_required
def eliminar_cliente(cliente_id):
    cliente = Cliente.query.get_or_404(cliente_id)
    db.session.delete(cliente)
    db.session.commit()
    flash('Cliente eliminado.', 'info')
    return redirect(url_for('clientes'))

@app.route('/clientes/<int:cliente_id>')
@login_required
def detalle_cliente(cliente_id):
    cliente = Cliente.query.get_or_404(cliente_id)
    citas = Cita.query.filter_by(cliente_id=cliente.id).order_by(Cita.fecha_inicio.desc()).all()
    return render_template('detalle_cliente.html', cliente=cliente, citas=citas)

@app.route('/citas')
@login_required
def citas():
    # Admin/manager ven todas, user solo las asignadas
    if current_user.role in ['admin', 'manager']:
        citas = Cita.query.order_by(Cita.fecha_inicio.desc()).all()
    else:
        citas = Cita.query.filter_by(usuario_id=current_user.id).order_by(Cita.fecha_inicio.desc()).all()
    return render_template('citas.html', citas=citas)

@app.route('/citas/nueva', methods=['GET', 'POST'])
@login_required
def nueva_cita():
    form = CitaForm()
    # Opciones de clientes
    form.cliente_id.choices = [(c.id, c.nombre) for c in Cliente.query.order_by(Cliente.nombre)]
    # Opciones de usuarios
    if current_user.role in ['admin', 'manager']:
        form.usuario_id.choices = [(u.id, u.username) for u in User.query.order_by(User.username)]
    else:
        form.usuario_id.choices = [(current_user.id, current_user.username)]
        form.usuario_id.data = current_user.id
    # Opciones de grupos
    form.grupo_id.choices = [(0, '-- Sin grupo --')] + [(g.id, g.nombre) for g in GrupoCliente.query.order_by(GrupoCliente.nombre)]
    grupo_id = request.args.get('grupo_id', type=int)
    if grupo_id and not form.grupo_id.data:
        form.grupo_id.data = grupo_id
    # Preseleccionar fecha/hora si viene por GET
    fecha_inicio = request.args.get('fecha_inicio')
    if fecha_inicio:
        try:
            from datetime import datetime
            form.fecha_inicio.data = datetime.fromisoformat(fecha_inicio)
        except Exception:
            pass
    if form.validate_on_submit():
        grupo_id_val = form.grupo_id.data if form.grupo_id.data and form.grupo_id.data != 0 else None
        citas_a_crear = []
        from datetime import timedelta, date, datetime as dt
        repetir_cada = form.repetir_cada.data
        repetir_hasta = form.repetir_hasta.data
        fecha_inicio = form.fecha_inicio.data
        fecha_fin = form.fecha_fin.data
        if repetir_cada != 'none' and repetir_hasta:
            actual = fecha_inicio
            while actual.date() <= repetir_hasta:
                fin = fecha_fin + (actual - fecha_inicio) if fecha_fin else None
                citas_a_crear.append(Cita(
                    titulo=form.titulo.data,
                    descripcion=form.descripcion.data,
                    fecha_inicio=actual,
                    fecha_fin=fin,
                    estado=form.estado.data,
                    ubicacion=form.ubicacion.data,
                    notas=form.notas.data,
                    cliente_id=form.cliente_id.data,
                    usuario_id=form.usuario_id.data,
                    grupo_cliente_id=grupo_id_val
                ))
                if repetir_cada == 'daily':
                    actual += timedelta(days=1)
                elif repetir_cada == 'weekly':
                    actual += timedelta(weeks=1)
                elif repetir_cada == 'monthly':
                    year = actual.year + (actual.month // 12)
                    month = (actual.month % 12) + 1
                    day = min(actual.day, 28)
                    actual = actual.replace(year=year, month=month, day=day)
        else:
            citas_a_crear.append(Cita(
                titulo=form.titulo.data,
                descripcion=form.descripcion.data,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                estado=form.estado.data,
                ubicacion=form.ubicacion.data,
                notas=form.notas.data,
                cliente_id=form.cliente_id.data,
                usuario_id=form.usuario_id.data,
                grupo_cliente_id=grupo_id_val
            ))
        for c in citas_a_crear:
            db.session.add(c)
        db.session.commit()
        if request.args.get('modal') == '1':
            return jsonify(success=True)
        flash('Cita creada exitosamente.', 'success')
        return redirect(url_for('citas'))
    # Si es modal, renderizar solo el formulario sin layout
    if request.args.get('modal') == '1':
        return render_template('cita_form.html', form=form, title='Nueva Cita', layout=False)
    return render_template('cita_form.html', form=form, title='Nueva Cita')

@app.route('/citas/<int:cita_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_cita(cita_id):
    cita = Cita.query.get_or_404(cita_id)
    # Solo el usuario asignado, admin o manager pueden editar
    if not (cita.usuario_id == current_user.id or current_user.role in ['admin', 'manager']):
        abort(403)
    form = CitaForm(obj=cita)
    form.cliente_id.choices = [(c.id, c.nombre) for c in Cliente.query.order_by(Cliente.nombre)]
    if current_user.role in ['admin', 'manager']:
        form.usuario_id.choices = [(u.id, u.username) for u in User.query.order_by(User.username)]
    else:
        form.usuario_id.choices = [(current_user.id, current_user.username)]
    form.grupo_id.choices = [(0, '-- Sin grupo --')] + [(g.id, g.nombre) for g in GrupoCliente.query.order_by(GrupoCliente.nombre)]
    if cita.grupo_cliente_id:
        form.grupo_id.data = cita.grupo_cliente_id
    if form.validate_on_submit():
        cita.titulo = form.titulo.data
        cita.descripcion = form.descripcion.data
        cita.fecha_inicio = form.fecha_inicio.data
        cita.fecha_fin = form.fecha_fin.data
        cita.estado = form.estado.data
        cita.ubicacion = form.ubicacion.data
        cita.notas = form.notas.data
        cita.cliente_id = form.cliente_id.data
        cita.usuario_id = form.usuario_id.data
        cita.grupo_cliente_id = form.grupo_id.data if form.grupo_id.data and form.grupo_id.data != 0 else None
        db.session.commit()
        flash('Cita actualizada.', 'success')
        return redirect(url_for('citas'))
    return render_template('cita_form.html', form=form, title='Editar Cita')

@app.route('/citas/<int:cita_id>/eliminar', methods=['POST'])
@login_required
def eliminar_cita(cita_id):
    cita = Cita.query.get_or_404(cita_id)
    if not (cita.usuario_id == current_user.id or current_user.role in ['admin', 'manager']):
        abort(403)
    db.session.delete(cita)
    db.session.commit()
    flash('Cita eliminada.', 'info')
    return redirect(url_for('citas'))

@app.route('/citas/<int:cita_id>')
@login_required
def detalle_cita(cita_id):
    cita = Cita.query.get_or_404(cita_id)
    return render_template('detalle_cita.html', cita=cita)

@app.route('/citas/calendario')
@login_required
def calendario_citas():
    return render_template('calendario_citas.html')

@app.route('/api/citas')
@login_required
def api_citas():
    if current_user.role in ['admin', 'manager']:
        citas = Cita.query.all()
    else:
        citas = Cita.query.filter_by(usuario_id=current_user.id).all()
    eventos = []
    for c in citas:
        eventos.append({
            'id': c.id,
            'title': c.titulo + ' - ' + c.cliente.nombre,
            'start': c.fecha_inicio.isoformat(),
            'end': c.fecha_fin.isoformat() if c.fecha_fin else None,
            'color': '#0d6efd' if c.estado == 'pendiente' else '#198754' if c.estado == 'confirmada' else '#dc3545' if c.estado == 'cancelada' else '#6c757d',
            'url': url_for('editar_cita', cita_id=c.id)
        })
    return jsonify(eventos)

@app.route('/facturas')
@login_required
def facturas():
    if current_user.role in ['admin', 'manager']:
        facturas = Factura.query.order_by(Factura.fecha.desc()).all()
    else:
        facturas = Factura.query.filter_by(usuario_id=current_user.id).order_by(Factura.fecha.desc()).all()
    return render_template('facturas.html', facturas=facturas)

@app.route('/clientes/<int:cliente_id>/facturas')
@login_required
def facturas_cliente(cliente_id):
    cliente = Cliente.query.get_or_404(cliente_id)
    facturas = Factura.query.filter_by(cliente_id=cliente.id).order_by(Factura.fecha.desc()).all()
    return render_template('facturas.html', facturas=facturas, cliente=cliente)

@app.route('/factura/nueva', methods=['GET', 'POST'])
@login_required
def factura_nueva():
    form = FacturaForm()
    form.cliente_id.choices = [(c.id, c.nombre) for c in Cliente.query.order_by(Cliente.nombre)]
    if form.validate_on_submit():
        cliente = Cliente.query.get(form.cliente_id.data)
        factura = Factura(
            numero=form.numero.data,
            fecha=form.fecha.data,
            concepto=form.concepto.data,
            importe=form.importe.data,
            notas=form.notas.data,
            cliente_id=cliente.id,
            usuario_id=current_user.id
        )
        db.session.add(factura)
        db.session.commit()
        rendered = render_template('factura_pdf.html',
            cliente=cliente,
            fecha=form.fecha.data,
            numero=form.numero.data,
            concepto=form.concepto.data,
            importe=form.importe.data,
            notas=form.notas.data,
            emisor=current_user
        )
        pdf = HTML(string=rendered).write_pdf()
        return send_file(
            io.BytesIO(pdf),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'Factura_{form.numero.data}.pdf'
        )
    return render_template('factura_form.html', form=form, title='Generar Factura')

@app.route('/facturas/<int:factura_id>')
@login_required
def detalle_factura(factura_id):
    factura = Factura.query.get_or_404(factura_id)
    return render_template('detalle_factura.html', factura=factura)

@app.route('/facturas/<int:factura_id>/pdf')
@login_required
def descargar_factura_pdf(factura_id):
    factura = Factura.query.get_or_404(factura_id)
    rendered = render_template('factura_pdf.html',
        cliente=factura.cliente,
        fecha=factura.fecha,
        numero=factura.numero,
        concepto=factura.concepto,
        importe=factura.importe,
        notas=factura.notas,
        emisor=factura.usuario
    )
    pdf = HTML(string=rendered).write_pdf()
    return send_file(
        io.BytesIO(pdf),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'Factura_{factura.numero}.pdf'
    )

@app.route('/todas-las-tareas')
@login_required
@require_role('admin', 'manager')
def todas_las_tareas():
    # Filtros similares a /tasks pero sin restricción de usuario
    query = Task.query
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    priority = request.args.get('priority')
    if priority:
        query = query.filter_by(priority=priority)
    category = request.args.get('category')
    if category:
        query = query.filter(Task.category.ilike(f"%{category}%"))
    search = request.args.get('search')
    if search:
        query = query.filter((Task.title.ilike(f"%{search}%")) | (Task.description.ilike(f"%{search}%")))
    order_by = request.args.get('order_by', 'created_at')
    if order_by == 'due_date':
        query = query.order_by(Task.due_date.asc().nullslast())
    elif order_by == 'priority':
        query = query.order_by(Task.priority.desc())
    else:
        query = query.order_by(Task.created_at.desc())
    assigned_to_id = request.args.get('assigned_to', type=int)
    if assigned_to_id:
        query = query.filter(Task.assigned_to_id == assigned_to_id)
    tasks = query.all()
    today = datetime.utcnow().date()
    for t in tasks:
        t.days_left = (t.due_date - today).days if t.due_date else '-'
    users = User.query.order_by(User.username).all()
    assigned_to_selected = assigned_to_id
    return render_template('todas_las_tareas.html', tasks=tasks, users=users, assigned_to_selected=assigned_to_selected)

@app.route('/api/tarea/<int:task_id>')
@login_required
def api_tarea_detalle(task_id):
    task = Task.query.get_or_404(task_id)
    return jsonify({
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'due_date': task.due_date.strftime('%d/%m/%Y') if task.due_date else '-',
        'priority': task.priority,
        'status': task.status,
        'category': task.category,
        'created_at': task.created_at.strftime('%d/%m/%Y %H:%M'),
        'updated_at': task.updated_at.strftime('%d/%m/%Y %H:%M'),
        'user': task.user.username,
        'assigned_to': task.assigned_to.username if task.assigned_to else '-',
        'days_left': (task.due_date - datetime.utcnow().date()).days if task.due_date else '-',
    })

@app.route('/ventas')
@login_required
def ventas():
    # Filtros
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    comercial = request.args.get('comercial')
    lugar = request.args.get('lugar')
    order_by = request.args.get('order_by', 'fecha')

    # Construir la consulta base
    query = Venta.query

    # Aplicar filtros
    if start_date and end_date:
        query = query.filter(Venta.fecha.between(start_date, end_date))
    if comercial:
        query = query.filter(Venta.nombre.ilike(f'%{comercial}%'))
    if lugar:
        query = query.filter(Venta.lugar.ilike(f'%{lugar}%'))

    # Ordenar resultados
    if order_by == 'fecha':
        query = query.order_by(Venta.fecha.desc())
    elif order_by == 'cantidad':
        query = query.order_by(Venta.cantidad.desc())
    elif order_by == 'nombre':
        query = query.order_by(Venta.nombre)

    # Obtener resultados
    ventas = query.all()
    total = sum(v.cantidad for v in ventas)

    return render_template('ventas.html', ventas=ventas, total=total)

@app.route('/ventas/nueva', methods=['GET', 'POST'])
@login_required
def nueva_venta():
    form = VentaForm()
    if form.validate_on_submit():
        venta = Venta(
            nombre=form.nombre.data,
            fecha=form.fecha.data,
            lugar=form.lugar.data,
            cantidad=form.cantidad.data,
            usuario_id=current_user.id,
            cliente_id=form.cliente_id.data if form.cliente_id.data != 0 else None
        )
        db.session.add(venta)
        db.session.commit()
        flash('Venta registrada exitosamente.', 'success')
        return redirect(url_for('ventas'))
    return render_template('nueva_venta.html', form=form)

@app.route('/ventas/<int:venta_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_venta(venta_id):
    venta = Venta.query.get_or_404(venta_id)
    if venta.usuario_id != current_user.id and current_user.role not in ['admin', 'manager']:
        abort(403)
    
    form = VentaForm(obj=venta)
    if form.validate_on_submit():
        venta.nombre = form.nombre.data
        venta.fecha = form.fecha.data
        venta.lugar = form.lugar.data
        venta.cantidad = form.cantidad.data
        venta.cliente_id = form.cliente_id.data if form.cliente_id.data != 0 else None
        db.session.commit()
        flash('Venta actualizada exitosamente.', 'success')
        return redirect(url_for('ventas'))
    return render_template('editar_venta.html', form=form, venta=venta)

@app.route('/ventas/<int:venta_id>/eliminar', methods=['POST'])
@login_required
def eliminar_venta(venta_id):
    venta = Venta.query.get_or_404(venta_id)
    if venta.usuario_id != current_user.id and current_user.role not in ['admin', 'manager']:
        abort(403)
    
    db.session.delete(venta)
    db.session.commit()
    flash('Venta eliminada exitosamente.', 'success')
    return redirect(url_for('ventas'))

@app.route('/ventas/grafico')
@login_required
def grafico_ventas():
    try:
        ventas = Venta.query.order_by(Venta.fecha).all()
        fechas = [v.fecha for v in ventas]
        cantidades = [v.cantidad for v in ventas]
        nombres = [v.nombre for v in ventas]

        fig = go.Figure()

        # Agregar puntos individuales
        for fecha, cantidad, nombre in zip(fechas, cantidades, nombres):
            fig.add_trace(go.Scatter(
                x=[fecha],
                y=[cantidad],
                mode='markers',
                name=f"{nombre} ({fecha})",
                marker=dict(size=10)
            ))

        # Agregar línea de tendencia
        fig.add_trace(go.Scatter(
            x=fechas,
            y=cantidades,
            mode='lines+markers',
            name='Tendencia',
            line=dict(color='blue')
        ))

        fig.update_layout(
            title="Ventas a lo Largo del Tiempo",
            xaxis_title="Fecha de la Venta",
            yaxis_title="Cantidad",
            template="plotly_white",
            showlegend=True
        )

        graph_html = pio.to_html(fig, full_html=False)
        return render_template('grafico_ventas.html', graph_html=graph_html)
    except Exception as e:
        flash(f'Error al generar el gráfico: {str(e)}', 'error')
        return redirect(url_for('ventas'))

@app.route('/grupos')
@login_required
def grupos():
    # Grupos propios, transferidos y compartidos
    grupos_propios = GrupoCliente.query.filter_by(usuario_id=current_user.id).all()
    grupos_transferidos = GrupoCliente.query.filter_by(transferido_a_id=current_user.id).all()
    grupos_compartidos = GrupoCliente.query.filter_by(es_privado=False).all() if current_user.role == 'admin' else []
    return render_template('grupos.html', grupos_propios=grupos_propios, grupos_transferidos=grupos_transferidos, grupos_compartidos=grupos_compartidos)

@app.route('/grupos/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_grupo():
    form = GrupoClienteForm()
    if form.validate_on_submit():
        grupo = GrupoCliente(
            nombre=form.nombre.data,
            notas=form.notas.data,
            usuario_id=current_user.id,
            es_privado=form.es_privado.data
        )
        for cliente_id in form.clientes.data:
            cliente = Cliente.query.get(cliente_id)
            if cliente:
                grupo.clientes.append(cliente)
        db.session.add(grupo)
        db.session.commit()
        flash('Grupo creado correctamente.', 'success')
        return redirect(url_for('grupos'))
    return render_template('grupo_form.html', form=form, title='Crear grupo')

@app.route('/grupos/<int:grupo_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_grupo(grupo_id):
    grupo = GrupoCliente.query.get_or_404(grupo_id)
    if not (grupo.usuario_id == current_user.id or current_user.role == 'admin'):
        abort(403)
    form = GrupoClienteForm(obj=grupo)
    if form.validate_on_submit():
        grupo.nombre = form.nombre.data
        grupo.notas = form.notas.data
        grupo.es_privado = form.es_privado.data
        grupo.clientes = [Cliente.query.get(cid) for cid in form.clientes.data]
        db.session.commit()
        flash('Grupo actualizado correctamente.', 'success')
        return redirect(url_for('ver_grupo', grupo_id=grupo.id))
    # Preseleccionar clientes
    form.clientes.data = [c.id for c in grupo.clientes]
    return render_template('grupo_form.html', form=form, title='Editar grupo')

@app.route('/grupos/<int:grupo_id>')
@login_required
def ver_grupo(grupo_id):
    grupo = GrupoCliente.query.get_or_404(grupo_id)
    if not (grupo.usuario_id == current_user.id or grupo.transferido_a_id == current_user.id or current_user.role == 'admin' or not grupo.es_privado):
        abort(403)
    return render_template('grupo_detalle.html', grupo=grupo)

@app.route('/grupos/<int:grupo_id>/transferir', methods=['GET', 'POST'])
@login_required
def transferir_grupo(grupo_id):
    grupo = GrupoCliente.query.get_or_404(grupo_id)
    # Permitir solo al dueño o admin/manager
    if not (grupo.usuario_id == current_user.id or current_user.role in ['admin', 'manager']):
        abort(403)
    form = TransferirGrupoForm()
    if form.validate_on_submit():
        grupo.transferido_a_id = form.usuario_id.data
        grupo.usuario_id = form.usuario_id.data
        db.session.commit()
        flash('Grupo transferido correctamente.', 'success')
        return redirect(url_for('grupos'))
    return render_template('transferir_grupo.html', form=form, grupo=grupo)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=2355, debug=True) 
