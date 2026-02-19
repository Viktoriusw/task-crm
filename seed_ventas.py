import random
from datetime import datetime, timedelta
from app import app, db
from models import User, Cliente, Venta

N_VENTAS = 100

with app.app_context():
    users = User.query.all()
    clientes = Cliente.query.all()
    lugares = ['Madrid', 'Barcelona', 'Valencia', 'Sevilla', 'Bilbao', 'Zaragoza', 'Málaga', 'Murcia']
    nombres_lugares = [l for l in lugares]
    nombres_agentes = [u.username for u in users]

    for _ in range(N_VENTAS):
        user = random.choice(users)
        cliente = random.choice(clientes) if clientes else None
        nombre = user.username
        fecha = datetime.utcnow() - timedelta(days=random.randint(0, 180))
        lugar = random.choice(lugares)
        cantidad = round(random.uniform(50, 1000), 2)
        venta = Venta(
            nombre=nombre,
            fecha=fecha.date(),
            lugar=lugar,
            cantidad=cantidad,
            usuario_id=user.id,
            cliente_id=cliente.id if cliente else None
        )
        db.session.add(venta)
    db.session.commit()
    print(f"{N_VENTAS} ventas ficticias generadas.") 