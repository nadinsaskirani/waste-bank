import bcrypt
from flask import Blueprint, g

import db
import validators as val
from auth_utils import roles_required
from errors import fail
from validators import json_body

bp = Blueprint('staff', __name__)

COLS = 'staff_id, full_name, username, role'
ROLES = ('admin', 'officer')


def me():
    # TODO: sesuaikan dengan auth_utils.py kamu.
    # Harus mengembalikan staff_id (angka) dari token yang sedang login.
    return int(g.user['sub'])


def get_staff(sid):
    row = db.query(f'SELECT {COLS} FROM staff WHERE staff_id = %s', (sid,), one=True)
    if row is None:
        fail(404, 'NOT_FOUND', 'Staff member not found')
    return row


def check_role(value):
    if value not in ROLES:
        fail(400, 'BAD_VALUE', 'role must be admin or officer', 'role')
    return value


@bp.post('/staff')
@roles_required('admin')
def create_staff():
    data = json_body()
    val.only_fields(data, {'full_name', 'username', 'password', 'role'})
    full_name = val.text(data.get('full_name'), 'full_name', 100)
    uname = val.username(data.get('username'))
    pw = val.password(data.get('password'))
    role = check_role(data.get('role'))

    # staff and customers share one login form, so usernames must not collide
    if (db.query('SELECT 1 FROM staff WHERE username = %s', (uname,), one=True)
            or db.query('SELECT 1 FROM customer WHERE username = %s', (uname,), one=True)):
        fail(409, 'DUPLICATE', 'Username is already in use', 'username')

    hashed = bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt(rounds=10)).decode('utf-8')
    new_id, _ = db.execute(
        'INSERT INTO staff (full_name, username, password_hash, role) '
        'VALUES (%s, %s, %s, %s)',
        (full_name, uname, hashed, role))
    db.commit()
    return get_staff(new_id), 201


@bp.get('/staff')
@roles_required('admin')
def list_staff():
    items = db.query(f'SELECT {COLS} FROM staff ORDER BY staff_id')
    return {'total': len(items), 'items': items}


@bp.get('/staff/<int:sid>')
@roles_required('admin')
def get_one_staff(sid):
    return get_staff(sid)


@bp.put('/staff/<int:sid>')
@roles_required('admin')
def update_staff(sid):
    data = json_body()
    val.only_fields(data, {'full_name', 'role'})
    if not data:
        fail(400, 'REQUIRED', 'Send at least one of full_name, role')
    get_staff(sid)

    sets, params = [], []
    if 'full_name' in data:
        sets.append('full_name = %s')
        params.append(val.text(data['full_name'], 'full_name', 100))
    if 'role' in data:
        sets.append('role = %s')
        params.append(check_role(data['role']))

    params.append(sid)
    db.execute('UPDATE staff SET ' + ', '.join(sets) + ' WHERE staff_id = %s', params)
    db.commit()
    row = get_staff(sid)
    return {'staff_id': row['staff_id'], 'full_name': row['full_name'], 'role': row['role']}


@bp.delete('/staff/<int:sid>')
@roles_required('admin')
def delete_staff(sid):
    get_staff(sid)
    if sid == me():
        fail(409, 'SELF_DELETE', 'You cannot delete your own account')
    c = db.query(
        'SELECT (SELECT COUNT(*) FROM deposit WHERE staff_id = %s) AS deposits, '
        '(SELECT COUNT(*) FROM withdrawal WHERE staff_id = %s) AS withdrawals, '
        '(SELECT COUNT(*) FROM price_list WHERE staff_id = %s) AS prices',
        (sid, sid, sid), one=True)
    if c['deposits'] or c['withdrawals'] or c['prices']:
        fail(409, 'IN_USE',
             f"Staff member has work history ({c['deposits']} deposits, "
             f"{c['withdrawals']} withdrawals, {c['prices']} prices) and cannot be deleted.")
    db.execute('DELETE FROM staff WHERE staff_id = %s', (sid,))
    db.commit()
    return {'deleted': sid}