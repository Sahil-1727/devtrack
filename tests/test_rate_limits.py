import unittest
from unittest.mock import patch
from app import create_app, db, bcrypt
from app.models import User
from app.main.assistant import _requests
from app.rate_limits import client_key
from tests.test_assistant import TestConfig


class RateLimitTests(unittest.TestCase):
    def setUp(self):
        class LimitTestConfig(TestConfig):
            RATELIMIT_STORAGE_URI = 'memory://'
            RATELIMIT_STRATEGY = 'moving-window'
        self.app = create_app(LimitTestConfig)
        self.client = self.app.test_client()
        _requests.clear()
        with self.app.app_context():
            db.create_all()
            db.session.add(User(username='Limited', email='limited@example.com',
                                password=bcrypt.generate_password_hash('password123').decode()))
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_login_budgets_shared_between_browser_and_api(self):
        for i in range(10):
            if i % 2:
                result = self.client.post('/api/login', json={'email': 'limited@example.com', 'password': 'wrong'})
            else:
                result = self.client.post('/auth/login', data={'email': 'limited@example.com', 'password': 'wrong'})
            self.assertNotEqual(result.status_code, 429)
        result = self.client.post('/api/login', json={'email': 'limited@example.com', 'password': 'wrong'})
        self.assertEqual(result.status_code, 429)
        self.assertIn('Retry-After', result.headers)
        self.assertIn('error', result.json)
        self.assertEqual(self.client.get('/api/health').status_code, 200)
        self.assertEqual(self.client.get('/auth/login').status_code, 200)

    def test_registration_is_limited_before_account_creation(self):
        for _ in range(3):
            self.assertNotEqual(self.client.post('/auth/register', data={}).status_code, 429)
        self.assertEqual(self.client.post('/auth/register', data={}).status_code, 429)

    def test_spoofed_forwarded_headers(self):
        with self.app.test_request_context(headers={'X-Forwarded-For': '1.1.1.1, 8.8.8.8'}):
            self.assertEqual(client_key(), 'ip:unknown')
            self.app.config['RATELIMIT_TRUST_RENDER_PROXY'] = True
            self.assertEqual(client_key(), 'ip:8.8.8.8')

    def test_ai_rejection_never_calls_provider(self):
        self.client.post('/auth/login', data={'email':'limited@example.com','password':'password123'})
        with patch('app.main.assistant.call_groq', return_value='Career advice') as model:
            for _ in range(6):
                self.assertEqual(self.client.post('/assistant/ask',json={'consent':True,'question':'Review my internship applications.'}).status_code,200)
            result = self.client.post('/assistant/ask',json={'consent':True,'question':'Review my internship applications.'})
            self.assertEqual(result.status_code,429)
            self.assertEqual(model.call_count,6)
            self.assertIn('Retry-After',result.headers)

    def test_ai_daily_limit_survives_minute_window_expiry(self):
        self.client.post('/auth/login', data={'email':'limited@example.com','password':'password123'})
        import time
        start = time.time()
        with patch('app.main.assistant.call_groq', return_value='Career advice') as model:
            for i in range(41):
                with patch('limits.storage.memory.time.time', return_value=start+i*61), patch('app.main.assistant.time.monotonic', return_value=i*61):
                    result = self.client.post('/assistant/ask',json={'consent':True,'question':'Review my internship applications.'})
                self.assertEqual(result.status_code,200 if i < 40 else 429, (i, dict(result.headers), result.json))
            self.assertEqual(model.call_count,40)

    def test_site_ai_budget_cannot_be_bypassed_with_multiple_accounts(self):
        with self.app.app_context():
            db.session.add_all([User(username=f'Account{i}',email=f'a{i}@example.com',password='unused') for i in range(201)])
            db.session.commit()
        with patch('app.main.assistant.call_groq', return_value='Career advice') as model:
            for i in range(201):
                with self.client.session_transaction() as session:
                    session['_user_id'] = str(i+2)
                    session['_fresh'] = True
                result = self.client.post('/assistant/ask',json={'consent':True,'question':'Review my internship applications.'})
                self.assertEqual(result.status_code,200 if i < 200 else 429, (i, dict(result.headers), result.json))
            self.assertEqual(model.call_count,200)
