"""Session and form workflows used by the React shell, on an isolated SQLite DB."""

import json
import re
import unittest

from flask import g
from app import bcrypt, create_app, db
from app.models import Application, User


class LocalConfig:
    TESTING = True
    SECRET_KEY = 'local-test-only'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    GROQ_API_KEY = ''


class ReactParityTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(LocalConfig)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def page(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(r'<script id="devtrack-bootstrap" type="application/json">(.*?)</script>', response.get_data(as_text=True))
        self.assertIsNotNone(match)
        return json.loads(match.group(1))

    def test_forms_sessions_and_ownership(self):
        self.assertEqual(self.client.post('/auth/register', data={}).status_code, 400)
        token = self.page('/auth/register')['csrf']
        response = self.client.post('/auth/register', data={
            'csrf_token': token, 'username': 'Preview', 'email': 'preview@example.com',
            'password': 'password123', 'confirm_password': 'password123'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.query.count(), 1)

        token = self.page('/auth/login')['csrf']
        response = self.client.post('/auth/login', data={
            'csrf_token': token, 'email': 'preview@example.com', 'password': 'password123'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.page('/dashboard')['data']['stats']['total'], 0)

        token = self.page('/application/new')['csrf']
        response = self.client.post('/application/new', data={
            'csrf_token': token, 'company': 'Northstar', 'role': 'Intern', 'status': 'Applied',
            'location': 'Remote', 'job_type': 'Internship', 'salary': '12000',
            'source': 'LinkedIn', 'notes': 'Follow up'
        })
        self.assertEqual(response.status_code, 302)
        record = Application.query.one()
        self.assertEqual(record.salary, 12000)
        dashboard = self.page('/dashboard')
        self.assertEqual(dashboard['data']['stats']['total'], 1)
        self.assertEqual(dashboard['data']['applications'][0]['location'], 'Remote')
        self.assertEqual(self.page('/dashboard?search=Northstar')['data']['pagination']['total'], 1)
        self.assertEqual(self.page('/dashboard?search=Missing')['data']['pagination']['total'], 0)
        self.assertEqual(self.page('/dashboard?status=Rejected')['data']['pagination']['total'], 0)
        invalid = self.client.post('/application/new', data={
            'csrf_token': token, 'company': '', 'role': 'Intern', 'status': 'Applied'
        })
        self.assertEqual(invalid.status_code, 200)
        self.assertEqual(Application.query.count(), 1)

        token = self.page(f'/application/edit/{record.id}')['csrf']
        response = self.client.post(f'/application/edit/{record.id}', data={
            'csrf_token': token, 'company': 'Northstar', 'role': 'Intern', 'status': 'Interview',
            'location': 'Remote', 'job_type': 'Internship', 'salary': '12000',
            'source': 'LinkedIn', 'notes': 'Prepare'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Application.query.one().status, 'Interview')
        self.assertEqual(self.page('/dashboard')['data']['stats']['interviews'], 1)
        self.assertEqual(self.page('/dashboard?status=Interview')['data']['pagination']['total'], 1)

        token = self.page('/profile')['csrf']
        response = self.client.post('/profile', data={
            'csrf_token': token, 'form_type': 'update_profile', 'username': 'Preview',
            'email': 'preview@example.com', 'college': 'Example College', 'branch': 'CS',
            'graduation_year': '2027', 'cgpa': '8.2', 'backlogs': '0',
            'internship_count': '0', 'project_count': '1', 'skills': 'Python, SQL'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.page('/profile')['data']['profile']['branch'], 'CS')

        token = self.page('/profile')['csrf']
        changed = self.client.post('/profile', data={
            'csrf_token': token, 'form_type': 'change_password',
            'current_password': 'password123', 'new_password': 'newpassword123',
            'confirm_password': 'newpassword123'
        })
        self.assertEqual(changed.status_code, 302)
        self.assertTrue(bcrypt.check_password_hash(User.query.filter_by(email='preview@example.com').one().password, 'newpassword123'))

        other = User(username='Other', email='other@example.com', password='local-test-only')
        db.session.add(other)
        db.session.commit()
        with self.client.session_transaction() as session:
            session['_user_id'] = str(other.id)
        g.pop('_login_user', None)
        self.assertEqual(self.page('/dashboard')['data']['stats']['total'], 0)
        self.assertEqual(self.client.get(f'/application/edit/{record.id}').status_code, 302)
        other_token = self.page('/dashboard')['csrf']
        self.assertEqual(self.client.post(f'/application/delete/{record.id}', data={'csrf_token': other_token}).status_code, 302)
        self.assertEqual(Application.query.count(), 1)
        with self.client.session_transaction() as session:
            session['_user_id'] = str(record.user_id)
        g.pop('_login_user', None)

        token = self.page('/dashboard')['csrf']
        self.assertEqual(self.client.post(f'/application/delete/{record.id}', data={'csrf_token': token}).status_code, 302)
        self.assertEqual(Application.query.count(), 0)
        self.assertEqual(self.client.get('/auth/logout').status_code, 302)
        self.assertEqual(self.client.get('/dashboard').status_code, 302)

    def test_dashboard_pagination(self):
        user = User(username='Pages', email='pages@example.com', password='local-test-only')
        db.session.add(user)
        db.session.flush()
        db.session.add_all([
            Application(company=f'Company {number}', role='Intern', status='Applied', user_id=user.id)
            for number in range(6)
        ])
        db.session.commit()
        with self.client.session_transaction() as session:
            session['_user_id'] = str(user.id)
        first = self.page('/dashboard')['data']['pagination']
        second = self.page('/dashboard?page=2')['data']
        self.assertEqual(first['total'], 6)
        self.assertEqual(first['pages'], 2)
        self.assertEqual(len(second['applications']), 1)


if __name__ == '__main__':
    unittest.main()
