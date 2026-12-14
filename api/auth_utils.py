import time
from functools import wraps

import jwt
from flask import current_app, g, request

from errors import fail

TOKEN_SECONDS = 3600


def make_token(user_id, role):
    now = int(time.time())
    payload = {'sub': str(user_id), 'role': role, 'iat': now, 'exp': now + TOKEN_SECONDS}
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get('Authorization', '')
        if not header:
            fail(401, 'NO_TOKEN', 'A token is required')
        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            fail(401, 'BAD_TOKEN', 'Token is invalid or expired')
        try:
            data = jwt.decode(parts[1], current_app.config['SECRET_KEY'], algorithms=['HS256'])
            g.user_id = int(data['sub'])
            g.role = data['role']
        except (jwt.InvalidTokenError, KeyError, ValueError):
            fail(401, 'BAD_TOKEN', 'Token is invalid or expired')
        return fn(*args, **kwargs)
    return wrapper


def roles_required(*roles):
    """Usage: @roles_required('admin') or @roles_required('admin', 'officer')"""
    def deco(fn):
        @login_required
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if g.role not in roles:
                fail(403, 'FORBIDDEN_ROLE', 'Only ' + ' or '.join(roles) + ' is allowed')
            return fn(*args, **kwargs)
        return wrapper
    return deco


def owner_or_roles(customer_id, *roles):
    """Customers may only touch their own data; the listed roles may touch anything."""
    if g.role in roles:
        return
    if g.role == 'customer' and g.user_id == customer_id:
        return
    fail(403, 'FORBIDDEN_OWNER', 'You may only view your own data')