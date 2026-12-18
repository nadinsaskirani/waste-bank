import bcrypt
from flask import Blueprint, request

import db
import validators as val
from auth_utils import login_required, owner_or_roles, roles_required
from errors import fail
from validators import json_body

bp = Blueprint('customers', __name__)

COLS = 'customer_id, full_name, phone, address, username, balance, joined_at'


def get_customer(cid):
    row = db.query(f'SELECT {COLS} FROM customer WHERE customer_id = %s', (cid,), one=True)
    if row is None:
        fail(404, 'NOT_FOUND', 'Customer not found')
    return row


def check_phone(raw):
    if raw is None:
        fail(400, 'REQUIRED', 'phone is required', 'phone')
    if not isinstance(raw, str):
        fail(400, 'BAD_TYPE', 'phone must be text made of digits (0-9)', 'phone')
    cleaned = raw.strip()
    if not (cleaned.isascii() and cleaned.isdigit()):
        fail(400, 'BAD_TYPE', 'phone must contain digits only (0-9), no letters or symbols', 'phone')
    return val.phone(cleaned)   # still used for the 8-15 digit length check


def page_params():
    out = []
    for name, default, low, high in (('page', 1, 1, 1000000), ('limit', 20, 1, 100)):
        raw = request.args.get(name)
        if raw is None or raw == '':
            out.append(default)
            continue
        if not raw.isdigit() or not (low <= int(raw) <= high):
            fail(400, 'BAD_VALUE', f'{name} must be a whole number between {low} and {high}', name)
        out.append(int(raw))
    return out[0], out[1]


@bp.post('/customers')
def create_customer():
    data = json_body()
    val.only_fields(data, {'full_name', 'phone', 'address', 'username', 'password'})
    full_name = val.text(data.get('full_name'), 'full_name', 100)
    tel = check_phone(data.get('phone'))
    uname = val.username(data.get('username'))
    pw = val.password(data.get('password'))
    address = val.text(data.get('address'), 'address', 200, required=False)

    # staff and customers share one login form, so usernames must not collide
    if (db.query('SELECT 1 FROM customer WHERE username = %s', (uname,), one=True)
            or db.query('SELECT 1 FROM staff WHERE username = %s', (uname,), one=True)):
        fail(409, 'DUPLICATE', 'Username is already in use', 'username')
    if db.query('SELECT 1 FROM customer WHERE phone = %s', (tel,), one=True):
        fail(409, 'DUPLICATE', 'Phone number is already in use', 'phone')

    hashed = bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt(rounds=10)).decode('utf-8')
    new_id, _ = db.execute(
        'INSERT INTO customer (full_name, phone, address, username, password_hash) '
        'VALUES (%s, %s, %s, %s, %s)',
        (full_name, tel, address, uname, hashed))
    db.commit()
    return get_customer(new_id), 201


@bp.get('/customers')
@roles_required('admin', 'officer')
def list_customers():
    page, limit = page_params()
    q = (request.args.get('q') or '').strip()
    where, params = '', []
    if q:
        if len(q) > 100:
            fail(400, 'TOO_LONG', 'q is at most 100 characters', 'q')
        where = 'WHERE full_name LIKE %s OR username LIKE %s OR phone LIKE %s'
        like = f'%{q}%'
        params = [like, like, like]
    total = db.query(f'SELECT COUNT(*) AS n FROM customer {where}', params, one=True)['n']
    items = db.query(
        f'SELECT {COLS} FROM customer {where} ORDER BY customer_id LIMIT %s OFFSET %s',
        params + [limit, (page - 1) * limit])
    return {'page': page, 'limit': limit, 'total': total, 'items': items}


@bp.get('/customers/<int:cid>')
@login_required
def get_one(cid):
    owner_or_roles(cid, 'admin', 'officer')
    return get_customer(cid)


@bp.put('/customers/<int:cid>')
@login_required
def update_customer(cid):
    owner_or_roles(cid, 'admin')
    data = json_body()
    val.only_fields(data, {'full_name', 'phone', 'address'})
    if not data:
        fail(400, 'REQUIRED', 'Send at least one of full_name, phone, address')
    get_customer(cid)

    sets, params = [], []
    if 'full_name' in data:
        sets.append('full_name = %s')
        params.append(val.text(data['full_name'], 'full_name', 100))
    if 'phone' in data:
        tel = check_phone(data['phone'])
        if db.query('SELECT 1 FROM customer WHERE phone = %s AND customer_id <> %s',
                    (tel, cid), one=True):
            fail(409, 'DUPLICATE', 'Phone number is already in use', 'phone')
        sets.append('phone = %s')
        params.append(tel)
    if 'address' in data:
        sets.append('address = %s')
        params.append(val.text(data['address'], 'address', 200, required=False))

    params.append(cid)
    db.execute('UPDATE customer SET ' + ', '.join(sets) + ' WHERE customer_id = %s', params)
    db.commit()
    return get_customer(cid)


@bp.delete('/customers/<int:cid>')
@roles_required('admin')
def delete_customer(cid):
    get_customer(cid)
    c = db.query(
        'SELECT (SELECT COUNT(*) FROM deposit WHERE customer_id = %s) AS deposits, '
        '(SELECT COUNT(*) FROM withdrawal WHERE customer_id = %s) AS withdrawals, '
        '(SELECT COUNT(*) FROM balance_ledger WHERE customer_id = %s) AS ledger',
        (cid, cid, cid), one=True)
    if c['deposits'] or c['withdrawals'] or c['ledger']:
        fail(409, 'IN_USE',
             f"Customer has transaction history ({c['deposits']} deposits, "
             f"{c['withdrawals']} withdrawals) and cannot be deleted. "
             "Transaction data must stay for audit.")
    db.execute('DELETE FROM customer WHERE customer_id = %s', (cid,))
    db.commit()
    return {'deleted': cid}


@bp.get('/customers/<int:cid>/balance')
@login_required
def balance(cid):
    owner_or_roles(cid, 'admin')
    row = get_customer(cid)
    return {'customer_id': cid, 'balance': row['balance']}


@bp.get('/customers/<int:cid>/ledger')
@login_required
def ledger(cid):
    owner_or_roles(cid, 'admin')
    get_customer(cid)
    page, limit = page_params()
    total = db.query('SELECT COUNT(*) AS n FROM balance_ledger WHERE customer_id = %s',
                     (cid,), one=True)['n']
    items = db.query(
        'SELECT ledger_id, entry_type, reference_id, amount, balance_after, created_at '
        'FROM balance_ledger WHERE customer_id = %s ORDER BY ledger_id DESC LIMIT %s OFFSET %s',
        (cid, limit, (page - 1) * limit))
    return {'customer_id': cid, 'page': page, 'limit': limit, 'total': total, 'items': items}
