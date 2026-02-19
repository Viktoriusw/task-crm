from app import app, db, User

with app.app_context():
    user = User.query.filter_by(email='rosuero.v@gmail.com').first()
    if user:
        print(f"Usuario encontrado: {user.username} (email: {user.email}) | Rol: {user.role}")
    else:
        print("No existe un usuario con ese email.") 