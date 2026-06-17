import unittest
import json
from app import app, db, User, Classroom, Inspection

class RoomsAppTestCase(unittest.TestCase):
    def setUp(self):
        # Configurar la app en modo de pruebas
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'  # Base de datos aislada en memoria
        app.config['SECRET_KEY'] = 'test-secret-key'
        self.app = app.test_client()
        
        with app.app_context():
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def register_and_login(self, email="test@institucion.edu", password="password123", name="Prof. Test"):
        # Helper para registrar e iniciar sesión estableciendo una cookie de sesión
        payload = {'name': name, 'email': email, 'password': password}
        response = self.app.post('/api/auth/register',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        return response

    def test_auth_flows(self):
        """Verifica el flujo completo de registro, consulta de perfil, logout y login de profesores."""
        # 1. Registro
        response = self.register_and_login()
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['email'], 'test@institucion.edu')
        self.assertEqual(data['name'], 'Prof. Test')

        # 2. Consultar perfil activo (me)
        response = self.app.get('/api/auth/me')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsNotNone(data['user'])
        self.assertEqual(data['user']['email'], 'test@institucion.edu')

        # 3. Cerrar sesión
        response = self.app.post('/api/auth/logout')
        self.assertEqual(response.status_code, 200)

        # 4. Consultar perfil activo tras logout (debe ser nulo)
        response = self.app.get('/api/auth/me')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsNone(data['user'])

        # 5. Iniciar sesión con credenciales registradas
        payload = {'email': 'test@institucion.edu', 'password': 'password123'}
        response = self.app.post('/api/auth/login',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['name'], 'Prof. Test')

    def test_classroom_creation(self):
        """Verifica la correcta creación e indexación de aulas teóricas e informática."""
        self.register_and_login()

        # Registrar aula teórica
        payload = {'name': 'Aula 101', 'room_type': 'Teórico'}
        response = self.app.post('/api/classrooms',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['name'], 'Aula 101')
        self.assertEqual(data['room_type'], 'Teórico')

        # Registrar aula informática
        payload = {'name': 'Laboratorio de Programación', 'room_type': 'Informática'}
        response = self.app.post('/api/classrooms',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 201)

        # Verificar listado de salones
        response = self.app.get('/api/classrooms')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 2)

    def test_inspections_validation_and_saves(self):
        """Verifica el envío de inspecciones y la correcta validación según el tipo de salón."""
        self.register_and_login()

        # Inyectamos salones de prueba
        with app.app_context():
            room_t = Classroom(name='Aula Magna', room_type='Teórico')
            room_i = Classroom(name='Laboratorio de Redes', room_type='Informática')
            db.session.add_all([room_t, room_i])
            db.session.commit()
            room_t_id = room_t.id
            room_i_id = room_i.id

        # 1. Inspección de Salón Teórico (debe exigir cables, proyector y pizarra)
        payload = {
            'classroom_id': room_t_id,
            'cleanliness': 'Excelente',
            'order_found': 'Excelente',
            'comments': 'Todo bien',
            'cables_ok': True,
            'projector_ok': True,
            'whiteboard_ok': True
        }
        response = self.app.post('/api/inspections',
                                 data=json.dumps(payload),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 201)

        # Intento fallido de inspección teórico sin marcar checklist
        payload_fail = {
            'classroom_id': room_t_id,
            'cleanliness': 'Excelente',
            'order_found': 'Excelente'
        }
        response = self.app.post('/api/inspections',
                                 data=json.dumps(payload_fail),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 400)

        # 2. Inspección de Aula de Informática (debe exigir mouse, teclado, funcionamiento)
        payload_lab = {
            'classroom_id': room_i_id,
            'cleanliness': 'Regular',
            'order_found': 'Bueno',
            'comments': 'Un mouse dañado',
            'equipment_ok': True,
            'mouse_count': 19,
            'keyboard_count': 20,
            'pc_status': 'PC 3 reporta lentitud'
        }
        response = self.app.post('/api/inspections',
                                 data=json.dumps(payload_lab),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['mouse_count'], 19)
        self.assertEqual(data['keyboard_count'], 20)

    def test_dashboard_attention_stat(self):
        """Verifica que el dashboard identifique correctamente salones que necesitan atención."""
        self.register_and_login()

        # Crear salón
        with app.app_context():
            room = Classroom(name='Aula de Pruebas', room_type='Teórico')
            db.session.add(room)
            db.session.commit()
            room_id = room.id

        # Enviar inspección donde el proyector falla
        payload = {
            'classroom_id': room_id,
            'cleanliness': 'Bueno',
            'order_found': 'Bueno',
            'comments': 'Proyector dañado',
            'cables_ok': True,
            'projector_ok': False,  # Falla
            'whiteboard_ok': True
        }
        self.app.post('/api/inspections',
                      data=json.dumps(payload),
                      content_type='application/json')

        # Consultar estadísticas del dashboard (debe contar needs_attention = 1)
        response = self.app.get('/api/dashboard/stats')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['total_classrooms'], 1)
        self.assertEqual(data['needs_attention'], 1)

if __name__ == '__main__':
    unittest.main()
