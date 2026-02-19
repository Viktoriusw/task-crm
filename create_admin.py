from app import app, db, User
from werkzeug.security import generate_password_hash

ADMIN_EMAIL = 'rosuero.v@gmail.com'
ADMIN_USERNAME = 'rosuero.v'
ADMIN_PASSWORD = 'admin1234'  # Cambia esta contraseña después de iniciar sesión

with app.app_context():
    user = User.query.filter_by(email=ADMIN_EMAIL).first()
    if user:
        user.role = 'admin'
        db.session.commit()
        print(f"El usuario {ADMIN_EMAIL} ya existía. Rol actualizado a admin.")
    else:
        new_user = User(
            username=ADMIN_USERNAME,
            email=ADMIN_EMAIL,
            password_hash=generate_password_hash(ADMIN_PASSWORD),
            role='admin',
            is_active=True
        )
        db.session.add(new_user)
        db.session.commit()
        print(f"Usuario admin creado: {ADMIN_EMAIL} | Contraseña: {ADMIN_PASSWORD}") 