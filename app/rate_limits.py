"""Request budgets. Redis shares counters across workers and restarts."""
import hashlib
import ipaddress

from flask import current_app, jsonify, request
from flask_login import current_user
from flask_limiter import Limiter
from app.frontend import render_frontend


def client_key():
    address = request.remote_addr or 'unknown'
    # Only trust the final proxy-appended address on Render. Never trust the
    # first user-supplied XFF value or forwarded headers on local/direct runs.
    if current_app.config.get('RATELIMIT_TRUST_RENDER_PROXY'):
        candidate = request.headers.get('X-Forwarded-For', '').split(',')[-1].strip()
        try:
            address = str(ipaddress.ip_address(candidate))
        except ValueError:
            pass
    return 'ip:' + address


def user_key():
    return f'user:{current_user.get_id()}' if current_user.is_authenticated else client_key()


def login_key():
    data = request.get_json(silent=True) if request.is_json else request.form
    email = data.get('email', '') if isinstance(data, dict) or hasattr(data, 'get') else ''
    digest = hashlib.sha256(str(email).strip().casefold().encode()).hexdigest()
    return 'login:' + digest


def init_rate_limits(app):
    limiter = Limiter(key_func=client_key, headers_enabled=True)
    limiter.init_app(app)

    def protect(endpoint, decorator):
        app.view_functions[endpoint] = decorator(app.view_functions[endpoint])

    # Both login methods consume the same budgets, preventing route switching.
    for endpoint in ('auth.login', 'api.api_login'):
        protect(endpoint, limiter.shared_limit('10 per minute;100 per hour', scope='login-ip', methods=['POST']))
        protect(endpoint, limiter.shared_limit('10 per 15 minutes', scope='login-account', key_func=login_key, methods=['POST']))
    protect('auth.register', limiter.limit('3 per hour;10 per day', methods=['POST']))
    protect('main.ask_assistant', limiter.limit('6 per minute;40 per day', key_func=user_key, methods=['POST']))
    protect('main.ask_assistant', limiter.limit('200 per day', key_func=lambda: 'ai-site-budget', methods=['POST']))
    for endpoint in tuple(app.view_functions):
        if endpoint.startswith('api.') and endpoint not in ('api.health', 'api.api_login'):
            protect(endpoint, limiter.shared_limit('120 per minute', scope='api-ip'))

    @app.errorhandler(429)
    def too_many_requests(error):
        message = 'Too many requests. Please wait before trying again.'
        if request.is_json or request.path.startswith('/api/'):
            return jsonify(success=False, error=message, message=message), 429
        return render_frontend('error', 'Too Many Requests', code=429,
                               heading='Please take a moment', message=message), 429
