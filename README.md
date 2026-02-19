# Task Manager

Aplicación web de gestión de tareas desarrollada con Flask, SQLAlchemy y Bootstrap 5.

## Estructura del Proyecto

```
task_manager/
├── app.py                 # Aplicación principal Flask
├── models.py              # Modelos de base de datos
├── forms.py               # Formularios WTF
├── requirements.txt       # Dependencias
├── config.py              # Configuración
├── static/
│   ├── css/
│   │   └── style.css      # Estilos personalizados
│   ├── js/
│   │   └── main.js        # JavaScript funcionalidades
│   └── img/               # Imágenes
├── templates/
│   ├── base.html          # Template base
│   ├── index.html         # Dashboard principal
│   ├── login.html         # Página de login
│   ├── register.html      # Página de registro
│   ├── profile.html       # Perfil de usuario
│   ├── tasks.html         # Lista de tareas
│   └── task_form.html     # Formulario de tarea
└── instance/
    └── database.db        # Base de datos SQLite
```

## Instalación y uso

1. Clona el repositorio
2. Instala las dependencias: `pip install -r requirements.txt`
3. Ejecuta la app: `python app.py`

--- 