import json
import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from app import create_app, db, bcrypt
from app.main.assistant import _requests, call_groq
from app.models import Application, User


class TestConfig:
    TESTING = True
    DEBUG = True
    SECRET_KEY = 'test-only'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = False
    GROQ_API_KEY = 'test-key'
    GROQ_MODEL = 'openai/gpt-oss-20b'


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        _requests.clear()
        first = User(username='First', email='first@example.com', password=bcrypt.generate_password_hash('password123').decode(), skills='Python, SQL', college='Test College')
        second = User(username='Second', email='second@example.com', password='second-secret')
        db.session.add_all([first, second])
        db.session.flush()
        db.session.add_all([
            Application(company='Northstar', role='Developer Intern', status='Interview', notes='Follow up on Monday', user_id=first.id),
            Application(company='Private Company', role='Analyst', status='Applied', user_id=second.id),
        ])
        db.session.commit()
        self.client = self.app.test_client()
        self.client.post('/auth/login', data={'email':'first@example.com','password':'password123'})

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def ask(self, question, consent=True, history=None):
        return self.client.post('/assistant/ask', json={'question':question, 'consent':consent, 'history':history or []})

    def test_dashboard_and_assistant_assets(self):
        page = self.client.get('/dashboard')
        self.assertEqual(page.status_code, 200)
        self.assertIn(b'Ask DevTrack AI', page.data)
        self.assertIn(b'assistant.js', page.data)

    def test_consent_required(self):
        response = self.ask('Review my internship applications.', consent=False)
        self.assertEqual(response.status_code, 400)

    def test_vague_and_unrelated_do_not_call_model(self):
        with patch('app.main.assistant.call_groq') as model:
            vague = self.ask('help me')
            unrelated = self.ask('What is the weather today?')
        self.assertFalse(vague.json['used_model'])
        self.assertFalse(unrelated.json['used_model'])
        model.assert_not_called()

    def test_context_is_scoped_to_signed_in_user(self):
        captured = {}
        def fake_model(question, context, history):
            captured.update(json.loads(context))
            return 'Prepare for your Northstar interview.'
        with patch('app.main.assistant.call_groq', side_effect=fake_model):
            response = self.ask('How should I prepare for my Northstar interview?')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json['used_model'])
        self.assertIn('Northstar', response.json['answer'])
        self.assertEqual(len(captured['applications']), 1)
        self.assertEqual(captured['applications'][0]['company'], 'Northstar')
        self.assertNotIn('password', captured['profile'])
        self.assertNotIn('api_token', captured['profile'])
        self.assertNotIn('email', captured['profile'])

    def test_rate_limit(self):
        with patch('app.main.assistant.call_groq', return_value='Career advice') as model:
            for _ in range(6):
                self.assertEqual(self.ask('Review my internship applications.').status_code, 200)
            response = self.ask('Review my internship applications.')
        self.assertEqual(response.status_code, 429)
        self.assertEqual(model.call_count, 6)

    def test_missing_key_is_clear_error(self):
        self.app.config['GROQ_API_KEY'] = ''
        page = self.client.get('/dashboard')
        self.assertIn(b'AI guidance will be available', page.data)
        self.assertNotIn(b'assistant.js', page.data)
        response = self.ask('Review my internship applications.')
        self.assertEqual(response.status_code, 503)
        self.assertIn('not configured', response.json['error'])

    def test_provider_payload_and_response(self):
        response_body = io.BytesIO(json.dumps({'choices': [{'message': {'content': 'Focus on the Northstar interview.'}}]}).encode())
        with patch('app.main.assistant.urlopen', return_value=response_body) as urlopen:
            answer = call_groq('How do I prepare for my internship interview?', '{"profile":{}}', [])
        self.assertEqual(answer, 'Focus on the Northstar interview.')
        request = urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload['model'], 'openai/gpt-oss-20b')
        self.assertEqual(payload['messages'][-1]['role'], 'user')
        self.assertNotIn('test-key', request.data.decode())

    def test_provider_errors_identify_configuration_problems(self):
        for code, expected in ((401, 'API key'), (403, 'Groq denied model access'), (404, 'model'), (429, 'free limit')):
            with self.subTest(code=code), patch('app.main.assistant.urlopen', side_effect=HTTPError('https://api.groq.com', code, 'failure', {}, None)):
                response = self.ask('How should I prepare for my internship interview?')
            self.assertEqual(response.status_code, 429 if code == 429 else 503)
            self.assertIn(expected, response.json['error'])

    def test_forbidden_provider_response_identifies_permission_level(self):
        for code, expected in (
            ('model_permission_blocked_org', 'organization level'),
            ('model_permission_blocked_project', 'project level'),
        ):
            body = io.BytesIO(json.dumps({'error': {'code': code}}).encode())
            error = HTTPError('https://api.groq.com', 403, 'forbidden', {}, body)
            with self.subTest(code=code), patch('app.main.assistant.urlopen', side_effect=error):
                response = self.ask('How should I prepare for my internship interview?')
            self.assertEqual(response.status_code, 503)
            self.assertIn(expected, response.json['error'])

    def test_provider_response_without_text_is_handled(self):
        response_body = io.BytesIO(json.dumps({'choices': [{'message': {'content': None}}]}).encode())
        with patch('app.main.assistant.urlopen', return_value=response_body):
            response = self.ask('How should I prepare for my internship interview?')
        self.assertEqual(response.status_code, 503)
        self.assertIn('unavailable', response.json['error'])


if __name__ == '__main__':
    unittest.main()
