from flask import Flask, render_template, request, redirect, url_for, flash
from pymongo import MongoClient
from dotenv import load_dotenv
import os
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

# Conexión a MongoDB
MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client["centralizacion_db"]
denuncias = db["denuncias"]
users_col = db["users"]

# Configurar Flask-Login
login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

# Clase User para Flask-Login (no es documento Mongo completo)
class User(UserMixin):
    def __init__(self, user_doc):
        self.id = str(user_doc.get("_id"))
        self.username = user_doc.get("username")
    # Flask-Login usa .get_id(); UserMixin lo provee

@login_manager.user_loader
def load_user(user_id):
    # Buscar usuario por _id (string)
    from bson.objectid import ObjectId
    doc = users_col.find_one({"_id": ObjectId(user_id)})
    if doc:
        return User(doc)
    return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/denunciar', methods=['POST'])
def denunciar():
    nombre = request.form.get('nombre')
    descripcion = request.form.get('descripcion')
    nueva_denuncia = {"nombre": nombre, "descripcion": descripcion}
    denuncias.insert_one(nueva_denuncia)
    return render_template('confirmacion.html', nombre=nombre, descripcion=descripcion)

# Rutas de autenticación
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user_doc = users_col.find_one({"username": username})
        if user_doc and check_password_hash(user_doc.get("password_hash"), password):
            user = User(user_doc)
            login_user(user)
            flash("Has iniciado sesión", "success")
            next_page = request.args.get('next')
            return redirect(next_page or url_for('admin'))
        else:
            flash("Usuario o contraseña incorrectos", "danger")
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Sesión cerrada", "info")
    return redirect(url_for('index'))

@app.route('/admin')
@login_required
def admin():
    # mostrar últimas 100 denuncias
    docs = list(denuncias.find().sort("_id", -1).limit(100))
    return render_template('admin.html', denuncias=docs, user=current_user)

# Ruta para crear un usuario admin inicial (opcional, solo local)
#@app.route('/create-admin', methods=['GET', 'POST'])
#def create_admin():
    # Esta ruta puede eliminarse tras crear el admin; o protegerla con token
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if users_col.find_one({"username": username}):
            flash("Usuario ya existe", "warning")
        else:
            password_hash = generate_password_hash(password)
            users_col.insert_one({"username": username, "password_hash": password_hash})
            flash("Usuario creado", "success")
            return redirect(url_for('login'))
    return render_template('create_admin.html')

if __name__ == '__main__':
    app.run(debug=True)


