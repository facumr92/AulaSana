from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    inspections = db.relationship('Inspection', backref='teacher', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
        
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class Classroom(db.Model):
    __tablename__ = 'classrooms'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    room_type = db.Column(db.String(50), nullable=False)  # 'Teórico' o 'Informática'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    inspections = db.relationship('Inspection', backref='classroom', lazy=True, cascade="all, delete-orphan")
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'room_type': self.room_type,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'last_status': self.get_last_status()
        }
        
    def get_last_status(self):
        # Consulta la última inspección realizada para este salón
        last_ins = Inspection.query.filter_by(classroom_id=self.id).order_by(Inspection.created_at.desc()).first()
        if last_ins:
            return {
                'cleanliness': last_ins.cleanliness,
                'order_found': last_ins.order_found,
                'date': last_ins.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'comments': last_ins.comments
            }
        return None

class Inspection(db.Model):
    __tablename__ = 'inspections'
    
    id = db.Column(db.Integer, primary_key=True)
    classroom_id = db.Column(db.Integer, db.ForeignKey('classrooms.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    cleanliness = db.Column(db.String(50), nullable=False)  # 'Excelente', 'Bueno', 'Regular', 'Malo'
    order_found = db.Column(db.String(50), nullable=False)  # 'Excelente', 'Bueno', 'Regular', 'Malo'
    comments = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Aula de Informática (específicos)
    equipment_ok = db.Column(db.Boolean, nullable=True)
    mouse_count = db.Column(db.Integer, nullable=True)
    keyboard_count = db.Column(db.Integer, nullable=True)
    pc_status = db.Column(db.Text, nullable=True)
    
    # Salón Teórico (específicos)
    cables_ok = db.Column(db.Boolean, nullable=True)
    projector_ok = db.Column(db.Boolean, nullable=True)
    whiteboard_ok = db.Column(db.Boolean, nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'classroom_id': self.classroom_id,
            'classroom_name': self.classroom.name if self.classroom else 'Desconocido',
            'room_type': self.classroom.room_type if self.classroom else 'Desconocido',
            'teacher_id': self.teacher_id,
            'teacher_name': self.teacher.name if self.teacher else 'Desconocido',
            'cleanliness': self.cleanliness,
            'order_found': self.order_found,
            'comments': self.comments or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            
            # Informática
            'equipment_ok': self.equipment_ok,
            'mouse_count': self.mouse_count,
            'keyboard_count': self.keyboard_count,
            'pc_status': self.pc_status or '',
            
            # Teórico
            'cables_ok': self.cables_ok,
            'projector_ok': self.projector_ok,
            'whiteboard_ok': self.whiteboard_ok
        }
