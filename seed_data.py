from app import app, db, User, Cliente, Task, Cita, Factura
from werkzeug.security import generate_password_hash
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker('es_ES')

ROLES = ['user', 'manager', 'admin']
ESTADOS_TAREA = ['pending', 'in_progress', 'completed']
PRIORIDADES = ['high', 'medium', 'low']
CATEGORIAS = ['Personal', 'Trabajo', 'Estudios', 'Otro']
ESTADOS_CITA = ['pendiente', 'confirmada', 'cancelada', 'completada']
ESTADOS_PROYECTO = ['activo', 'en pausa', 'completado', 'cancelado']

with app.app_context():
    db.drop_all()
    db.create_all()

    # Usuarios
    users = []
    for i in range(20):
        role = random.choices(ROLES, weights=[0.7, 0.2, 0.1])[0]
        user = User(
            username=fake.user_name() + str(i),
            email=fake.unique.email(),
            password_hash=generate_password_hash('test1234'),
            role=role,
            is_active=True
        )
        db.session.add(user)
        users.append(user)
    db.session.commit()

    # Clientes
    clientes = []
    for i in range(50):
        cliente = Cliente(
            nombre=fake.name(),
            email=fake.unique.email(),
            telefono=fake.phone_number(),
            empresa=fake.company(),
            notas=fake.sentence()
        )
        db.session.add(cliente)
        clientes.append(cliente)
    db.session.commit()

    # Tareas
    for _ in range(200):
        user = random.choice(users)
        tarea = Task(
            title=fake.sentence(nb_words=4),
            description=fake.text(max_nb_chars=100),
            due_date=fake.date_between(start_date='-30d', end_date='+30d'),
            priority=random.choice(PRIORIDADES),
            status=random.choice(ESTADOS_TAREA),
            category=random.choice(CATEGORIAS),
            user_id=user.id,
            assigned_to_id=random.choice(users).id
        )
        db.session.add(tarea)
    db.session.commit()

    # Citas
    for _ in range(100):
        user = random.choice(users)
        cliente = random.choice(clientes)
        fecha_inicio = fake.date_time_between(start_date='-15d', end_date='+15d')
        cita = Cita(
            titulo=fake.sentence(nb_words=3),
            descripcion=fake.text(max_nb_chars=80),
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_inicio + timedelta(hours=random.randint(1, 3)),
            estado=random.choice(ESTADOS_CITA),
            ubicacion=fake.address(),
            notas=fake.sentence(),
            cliente_id=cliente.id,
            usuario_id=user.id
        )
        db.session.add(cita)
    db.session.commit()

    # Facturas
    for _ in range(50):
        user = random.choice(users)
        cliente = random.choice(clientes)
        fecha = fake.date_between(start_date='-60d', end_date='today')
        factura = Factura(
            numero=f"F-{fake.unique.random_int(1000, 9999)}",
            fecha=fecha,
            concepto=fake.sentence(nb_words=5),
            importe=str(round(random.uniform(100, 2000), 2)),
            notas=fake.sentence(),
            cliente_id=cliente.id,
            usuario_id=user.id
        )
        db.session.add(factura)
    db.session.commit()

    print('¡Base de datos poblada con datos ficticios!') 