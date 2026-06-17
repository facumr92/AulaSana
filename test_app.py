import unittest
import json
from app import app, db, Task

class TaskTestCase(unittest.TestCase):
    def setUp(self):
        # Configurar la app para modo pruebas
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'  # BD en memoria para rapidez
        self.app = app.test_client()
        
        # Inicializar BD y tablas
        with app.app_context():
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_empty_tasks(self):
        """Verifica que inicialmente no haya tareas y la API devuelva una lista vacía."""
        response = self.app.get('/api/tasks')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.data), [])

    def test_create_task(self):
        """Prueba la creación exitosa de una tarea con todos sus campos opcionales."""
        payload = {
            'title': 'Test Task',
            'description': 'Test Description',
            'priority': 'Alta',
            'category': 'Trabajo',
            'due_date': '2026-06-20'
        }
        response = self.app.post('/api/tasks', 
                                 data=json.dumps(payload),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertEqual(data['title'], 'Test Task')
        self.assertEqual(data['description'], 'Test Description')
        self.assertEqual(data['priority'], 'Alta')
        self.assertEqual(data['category'], 'Trabajo')
        self.assertEqual(data['due_date'], '2026-06-20')
        self.assertEqual(data['completed'], False)

    def test_create_task_invalid_title(self):
        """Prueba que falle la creación si el título está vacío o contiene solo espacios."""
        payload = {'title': '   '}
        response = self.app.post('/api/tasks', 
                                 data=json.dumps(payload),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('error', data)

    def test_update_task(self):
        """Prueba la edición o actualización de campos de una tarea existente."""
        # Primero insertamos una tarea manualmente en la base de datos
        with app.app_context():
            task = Task(title='Original Task', completed=False)
            db.session.add(task)
            db.session.commit()
            task_id = task.id

        # Enviamos cambios a través del endpoint PUT
        payload = {'title': 'Updated Title', 'completed': True}
        response = self.app.put(f'/api/tasks/{task_id}', 
                                data=json.dumps(payload),
                                content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['title'], 'Updated Title')
        self.assertEqual(data['completed'], True)

    def test_delete_task(self):
        """Prueba la eliminación correcta de una tarea."""
        # Insertamos una tarea manualmente
        with app.app_context():
            task = Task(title='To Delete')
            db.session.add(task)
            db.session.commit()
            task_id = task.id

        # La eliminamos mediante la petición DELETE
        response = self.app.delete(f'/api/tasks/{task_id}')
        self.assertEqual(response.status_code, 200)
        
        # Verificamos que ya no aparezca en la lista de tareas
        response = self.app.get('/api/tasks')
        self.assertEqual(json.loads(response.data), [])

    def test_stats(self):
        """Prueba que los cálculos del panel de estadísticas funcionen correctamente."""
        # Insertar varias tareas para los cálculos estadísticos
        with app.app_context():
            task1 = Task(title='Task 1', completed=True)
            task2 = Task(title='Task 2', completed=False, priority='Alta')
            task3 = Task(title='Task 3', completed=False, priority='Baja')
            db.session.add_all([task1, task2, task3])
            db.session.commit()

        response = self.app.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['total'], 3)
        self.assertEqual(data['completed'], 1)
        self.assertEqual(data['pending'], 2)
        self.assertEqual(data['completion_rate'], 33.3)
        self.assertEqual(data['by_priority']['Alta'], 1)
        self.assertEqual(data['by_priority']['Baja'], 1)

if __name__ == '__main__':
    unittest.main()
