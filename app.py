import os
from flask import Flask, jsonify, request, render_template, session
from datetime import datetime
from functools import wraps
from models import db, User, Classroom, Inspection

app = Flask(__name__)

# Configuración de clave secreta para sesiones
app.secret_key = 'development-secret-key-for-control-salones-app'

# Configuración de la base de datos SQLite (usamos salones.db para iniciar limpio)
db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'salones.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Crear las tablas al iniciar si no existen
with app.app_context():
    db.create_all()

# --- Decorador de Autenticación ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'No autorizado. Debe iniciar sesión.'}), 401
        return f(*args, **kwargs)
    return decorated_function

# --- Rutas de Plantillas HTML ---
@app.route('/')
def index():
    return render_template('index.html')

# --- API de Autenticación ---

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not name or not email or not password:
        return jsonify({'error': 'Todos los campos son obligatorios (Nombre, Email, Contraseña).'}), 400
        
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'El correo electrónico ya está registrado.'}), 400
        
    user = User(name=name, email=email)
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    # Iniciar sesión automáticamente después de registrarse
    session['user_id'] = user.id
    
    return jsonify(user.to_dict()), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not email or not password:
        return jsonify({'error': 'Email y contraseña son obligatorios.'}), 400
        
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Credenciales incorrectas.'}), 401
        
    session['user_id'] = user.id
    return jsonify(user.to_dict()), 200

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({'message': 'Sesión cerrada correctamente.'}), 200

@app.route('/api/auth/me', methods=['GET'])
def me():
    if 'user_id' not in session:
        return jsonify({'user': None}), 200
        
    user = db.session.get(User, session['user_id'])
    if not user:
        session.pop('user_id', None)
        return jsonify({'user': None}), 200
        
    return jsonify({'user': user.to_dict()}), 200

# --- API de Salones ---

@app.route('/api/classrooms', methods=['GET'])
def get_classrooms():
    classrooms = Classroom.query.order_by(Classroom.name.asc()).all()
    return jsonify([c.to_dict() for c in classrooms])

@app.route('/api/classrooms', methods=['POST'])
@login_required
def create_classroom():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    room_type = data.get('room_type', '').strip()
    
    if not name or not room_type:
        return jsonify({'error': 'El nombre y el tipo de salón son obligatorios.'}), 400
        
    if room_type not in ['Teórico', 'Informática']:
        return jsonify({'error': 'Tipo de salón inválido. Debe ser "Teórico" o "Informática".'}), 400
        
    if Classroom.query.filter_by(name=name).first():
        return jsonify({'error': 'Ya existe un salón registrado con este nombre.'}), 400
        
    classroom = Classroom(name=name, room_type=room_type)
    db.session.add(classroom)
    db.session.commit()
    
    return jsonify(classroom.to_dict()), 201

# --- API de Inspecciones ---

@app.route('/api/inspections', methods=['GET'])
def get_inspections():
    classroom_id = request.args.get('classroom_id')
    query = Inspection.query
    
    if classroom_id:
        query = query.filter_by(classroom_id=classroom_id)
        
    inspections = query.order_by(Inspection.created_at.desc()).all()
    return jsonify([ins.to_dict() for ins in inspections])

@app.route('/api/inspections', methods=['POST'])
@login_required
def create_inspection():
    data = request.get_json() or {}
    classroom_id = data.get('classroom_id')
    cleanliness = data.get('cleanliness', '').strip()
    order_found = data.get('order_found', '').strip()
    comments = data.get('comments', '').strip()
    
    if not classroom_id or not cleanliness or not order_found:
        return jsonify({'error': 'El salón, la limpieza y el orden son campos obligatorios.'}), 400
        
    classroom = db.session.get(Classroom, classroom_id)
    if not classroom:
        return jsonify({'error': 'El salón seleccionado no existe.'}), 404
        
    ratings = ['Excelente', 'Bueno', 'Regular', 'Malo']
    if cleanliness not in ratings or order_found not in ratings:
        return jsonify({'error': 'Calificación de orden o limpieza no válida.'}), 400
        
    # Inicializar campos de inspección
    inspection = Inspection(
        classroom_id=classroom_id,
        teacher_id=session['user_id'],
        cleanliness=cleanliness,
        order_found=order_found,
        comments=comments
    )
    
    # Validaciones y asignación según el tipo de salón
    if classroom.room_type == 'Informática':
        equipment_ok = data.get('equipment_ok')
        mouse_count = data.get('mouse_count')
        keyboard_count = data.get('keyboard_count')
        pc_status = data.get('pc_status', '').strip()
        
        if equipment_ok is None or mouse_count is None or keyboard_count is None:
            return jsonify({'error': 'Para aulas de informática debe completar: funcionamiento de equipos, mouse y teclado.'}), 400
            
        try:
            mouse_count = int(mouse_count)
            keyboard_count = int(keyboard_count)
            if mouse_count < 0 or keyboard_count < 0:
                raise ValueError()
        except ValueError:
            return jsonify({'error': 'La cantidad de mouse y teclados debe ser un número entero mayor o igual a 0.'}), 400
            
        inspection.equipment_ok = bool(equipment_ok)
        inspection.mouse_count = mouse_count
        inspection.keyboard_count = keyboard_count
        inspection.pc_status = pc_status
        
    elif classroom.room_type == 'Teórico':
        cables_ok = data.get('cables_ok')
        projector_ok = data.get('projector_ok')
        whiteboard_ok = data.get('whiteboard_ok')
        
        if cables_ok is None or projector_ok is None or whiteboard_ok is None:
            return jsonify({'error': 'Para salones teóricos debe verificar cables, proyector y pizarra.'}), 400
            
        inspection.cables_ok = bool(cables_ok)
        inspection.projector_ok = bool(projector_ok)
        inspection.whiteboard_ok = bool(whiteboard_ok)
        
    db.session.add(inspection)
    db.session.commit()
    
    return jsonify(inspection.to_dict()), 201

# --- API del Dashboard ---

@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    total_classrooms = Classroom.query.count()
    labs = Classroom.query.filter_by(room_type='Informática').count()
    theories = Classroom.query.filter_by(room_type='Teórico').count()
    total_inspections = Inspection.query.count()
    
    # Calcular cuántos salones requieren atención según su última inspección
    classrooms = Classroom.query.all()
    needs_attention = 0
    
    for c in classrooms:
        # Última inspección de este salón
        last_ins = Inspection.query.filter_by(classroom_id=c.id).order_by(Inspection.created_at.desc()).first()
        if last_ins:
            attention = False
            # Si el orden o la limpieza son malos o regulares, requiere atención
            if last_ins.cleanliness in ['Malo', 'Regular'] or last_ins.order_found in ['Malo', 'Regular']:
                attention = True
            # Controles específicos
            elif c.room_type == 'Informática' and not last_ins.equipment_ok:
                attention = True
            elif c.room_type == 'Teórico' and (not last_ins.cables_ok or not last_ins.projector_ok or not last_ins.whiteboard_ok):
                attention = True
                
            if attention:
                needs_attention += 1
                
    return jsonify({
        'total_classrooms': total_classrooms,
        'labs': labs,
        'theories': theories,
        'total_inspections': total_inspections,
        'needs_attention': needs_attention
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
