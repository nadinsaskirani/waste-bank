import bcrypt
from flask import Blueprint, g

import db
from auth_utils import TOKEN_SECONDS, login_required, make_token
from errors import fail
from validators import json_body

bp = Blueprint('auth', __name__)

# used so that an unknown username takes about as long as a wrong password
DUMMY_HASH = bcrypt.hashpw(b'dummy-password', bcrypt.gensalt(rounds=10)).decode('utf-8')


def check_password(password, stored):
    try:
        return bcrypt.checkpw(password.encode('utf-8'), stored.encode('utf-8'))
    except ValueError:      # placeholder hash or password over 72 bytes
        return False


@bp.post('/auth/login')
def login():
    data = json_body()
    uname = data.get('username')
    pw = data.get('password')
    if not isinstance(uname, str) or not isinstance(pw, str) or not uname or not pw:
        fail(400, 'REQUIRED', 'username and password are required')

    user = db.query('SELECT staff_id AS id, password_hash, role FROM staff WHERE username = %s',
                    (uname,), one=True)
    role = user['role'] if user else None
    if not user:
        user = db.query('SELECT customer_id AS id, password_hash FROM customer WHERE username = %s',
                        (uname,), one=True)
        role = 'customer' if user else None

    if user:
        ok = check_password(pw, user['password_hash'])
    else:
        check_password(pw, DUMMY_HASH)
        ok = False

    if not ok:
        fail(401, 'INVALID_LOGIN', 'Invalid username or password')

    token = make_token(user['id'], role)
    return {'token': token, 'role': role, 'user_id': user['id'], 'expires_in': TOKEN_SECONDS}


@bp.get('/auth/me')
@login_required
def me():
    return {'user_id': g.user_id, 'role': g.role}
