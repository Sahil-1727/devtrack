"""Presentation adapter for the React client; no persistence or business rules."""

import json
from pathlib import Path

from flask import current_app, get_flashed_messages, render_template, request, url_for
from flask_login import current_user
from flask_wtf.csrf import generate_csrf


def field_data(form, names):
    fields = {}
    for name in names:
        field = getattr(form, name)
        fields[name] = {
            'label': field.label.text,
            'value': field.data,
            'errors': list(field.errors),
            'choices': list(field.choices) if getattr(field, 'choices', None) is not None else None,
        }
        if name in ('password', 'confirm_password', 'current_password', 'new_password'):
            fields[name]['value'] = ''
    return fields


def application_data(app):
    return {
        'id': app.id, 'company': app.company, 'role': app.role,
        'status': app.status,
        'date_applied': app.date_applied.strftime('%d %b %Y') if app.date_applied else '',
        'location': app.location, 'job_type': app.job_type, 'salary': app.salary,
        'source': app.source, 'notes': app.notes,
    }


def frontend_assets():
    manifest_path = Path(current_app.static_folder) / 'react' / '.vite' / 'manifest.json'
    if not manifest_path.exists():
        raise RuntimeError('React build missing. Run npm run build in frontend/.')
    manifest = json.loads(manifest_path.read_text())
    entry = manifest['src/main.tsx']
    return {
        'script': url_for('static', filename='react/' + entry['file']),
        'styles': [url_for('static', filename='react/' + name) for name in entry.get('css', [])],
    }


def render_frontend(page, title, **data):
    bootstrap = {
        'page': page,
        'title': title,
        'data': data,
        'csrf': generate_csrf(),
        'authenticated': current_user.is_authenticated,
        'user': {'username': current_user.username, 'email': current_user.email} if current_user.is_authenticated else None,
        'flashes': [{'category': category, 'message': message} for category, message in get_flashed_messages(with_categories=True)],
        'path': request.path,
    }
    return render_template('react.html', title=title, bootstrap=bootstrap, assets=frontend_assets())
